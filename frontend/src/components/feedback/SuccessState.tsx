import { CheckCircle2 } from "lucide-react";

interface SuccessStateProps {
  message: string;
}

export function SuccessState({
  message,
}: SuccessStateProps) {
  return (
    <div
      role="status"
      className="flex items-center gap-3 rounded-lg border border-green-600/30 bg-green-600/5 p-4 text-sm"
    >
      <CheckCircle2 className="h-5 w-5 shrink-0 text-green-600" />

      <span>{message}</span>
    </div>
  );
}