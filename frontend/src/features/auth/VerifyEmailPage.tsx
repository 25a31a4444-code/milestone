import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { CheckCircle2, AlertTriangle } from "lucide-react";
import { apiRequest } from "../../lib/api";
import { BrandLogo, GlassCard } from "../../components/ui/Shared";

export function VerifyEmailPage() {
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token") || "";
  const [state, setState] = useState<"loading" | "ok" | "error">("loading");
  const [message, setMessage] = useState("Verifying your email address…");

  useEffect(() => {
    if (!token) {
      setState("error");
      setMessage("Verification token is missing from the link.");
      return;
    }
    apiRequest<{ message: string }>("/auth/verify-email", {
      method: "POST",
      body: JSON.stringify({ token }),
    })
      .then((res) => {
        setState("ok");
        setMessage(res.message || "Email verified successfully.");
      })
      .catch((err: any) => {
        setState("error");
        setMessage(err?.message || "This verification link is invalid or expired.");
      });
  }, [token]);

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#0B1222] px-4 py-10">
      <div className="w-full max-w-md space-y-5">
        <div className="flex justify-center">
          <BrandLogo />
        </div>
        <GlassCard className="p-6 sm:p-8 text-center space-y-4">
          {state === "ok" ? (
            <CheckCircle2 className="mx-auto h-10 w-10 text-emerald-300" />
          ) : state === "error" ? (
            <AlertTriangle className="mx-auto h-10 w-10 text-rose-300" />
          ) : null}
          <h1 className="text-lg font-bold text-[#F5F7FF]">
            {state === "ok" ? "Email Verified" : state === "error" ? "Verification Failed" : "Verifying Email…"}
          </h1>
          <p className="text-xs text-[#A7B0C5]">{message}</p>
          <Link to="/" className="btn-primary w-full justify-center">
            Continue to MILESTONE
          </Link>
        </GlassCard>
      </div>
    </div>
  );
}
