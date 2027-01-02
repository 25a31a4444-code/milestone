from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.agents.orchestrator import orchestrate
from app.api.deps import get_current_user
from app.core.rate_limit import check_rate_limit, get_client_ip
from app.db.models import Conversation, ConversationMessage, User
from app.db.session import get_db
from app.services.llm_client import get_llm_status
from app.services.profile_helper import build_profile_dict

router = APIRouter(prefix="/assistant", tags=["AI Assistant & Agents"])


class ChatRequest(BaseModel):
    message: str = Field(min_length=2, max_length=2000)
    conversation_id: Optional[int] = None


@router.get("/status")
def assistant_status():
    st = get_llm_status()
    return {
        **st,
        "agents": (
            [
                "Skill Agent",
                "Career Agent",
                "Internship Agent",
                "Hackathon Agent",
                "Scholarship Agent",
                "Recommendation Agent",
            ]
            if st.get("configured")
            else []
        ),
    }


@router.get("/conversations")
def list_conversations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    convs = (
        db.query(Conversation)
        .filter(Conversation.user_id == user.id)
        .order_by(Conversation.updated_at.desc())
        .all()
    )
    return [
        {
            "id": c.id,
            "title": c.title,
            "message_count": len(c.messages),
            "updated_at": c.updated_at.isoformat() if c.updated_at else None,
        }
        for c in convs
    ]


@router.get("/conversations/{conv_id}")
def get_conversation(conv_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conv = db.query(Conversation).filter(Conversation.id == conv_id, Conversation.user_id == user.id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return {
        "id": conv.id,
        "title": conv.title,
        "messages": [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "mode": m.mode,
                "agents_invoked": m.agents_invoked or [],
                "links": m.links or [],
                "created_at": m.created_at.isoformat() if m.created_at else None,
            }
            for m in conv.messages
        ],
    }


@router.post("/chat")
async def chat(
    payload: ChatRequest,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    check_rate_limit("assistant_chat", f"{user.id}:{get_client_ip(request)}", max_requests=15, window_seconds=60)
    if payload.conversation_id:
        conv = (
            db.query(Conversation)
            .filter(Conversation.id == payload.conversation_id, Conversation.user_id == user.id)
            .first()
        )
        if not conv:
            raise HTTPException(status_code=404, detail="Conversation not found.")
    else:
        title = payload.message.strip()[:56] + ("..." if len(payload.message.strip()) > 56 else "")
        conv = Conversation(user_id=user.id, title=title)
        db.add(conv)
        db.flush()

    history = [{"role": m.role, "content": m.content} for m in conv.messages[-8:]]
    user_msg = ConversationMessage(
        conversation_id=conv.id,
        role="user",
        content=payload.message.strip(),
        mode="user",
    )
    db.add(user_msg)
    db.flush()

    profile_data = build_profile_dict(user, db)
    result = await orchestrate(payload.message.strip(), profile_data, db, history=history)

    ai_msg = ConversationMessage(
        conversation_id=conv.id,
        role="assistant",
        content=result["answer"],
        mode=result["mode"],
        agents_invoked=result["agents_invoked"],
        links=result["links"],
    )
    db.add(ai_msg)
    db.commit()
    db.refresh(ai_msg)

    return {
        "conversation_id": conv.id,
        "conversation_title": conv.title,
        "message": {
            "id": ai_msg.id,
            "role": ai_msg.role,
            "content": ai_msg.content,
            "mode": ai_msg.mode,
            "agents_invoked": ai_msg.agents_invoked,
            "links": ai_msg.links,
            "created_at": ai_msg.created_at.isoformat() if ai_msg.created_at else None,
        },
    }


@router.delete("/conversations/{conv_id}")
def delete_conversation(conv_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conv = db.query(Conversation).filter(Conversation.id == conv_id, Conversation.user_id == user.id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    db.delete(conv)
    db.commit()
    return {"status": "deleted", "id": conv_id}
