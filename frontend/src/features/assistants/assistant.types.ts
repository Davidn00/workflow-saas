export type AssistantType =
  | "GENERAL"
  | "CRM"
  | "TASK"
  | "APPROVALS";

export type Citation = {
  reference: string;
  source_type: string;
  source_id: string;
  title: string;
};

export type AssistantMessage = {
  id: string;
  role: "USER" | "ASSISTANT";
  content: string;
  citations: Citation[];
  created_at: string;
};

export type Conversation = {
  id: string;
  assistant_type: AssistantType;
  locale: "es" | "en";
  title: string;
  created_at: string;
};

export type ActionProposal = {
  id: string;
  assistant_type: AssistantType;
  action_type: string;
  status:
    | "PENDING"
    | "CONFIRMED"
    | "EXECUTED"
    | "REJECTED"
    | "EXPIRED"
    | "FAILED";
  payload: Record<string, unknown>;
  expires_at: string;
};

export type AssistantStreamEvent =
  | {
      type: "token";
      content: string;
    }
  | {
      type: "citations";
      citations: Citation[];
    }
  | {
      type: "proposal";
      proposal: ActionProposal;
    }
  | {
      type: "done";
      message_id: string;
    }
  | {
      type: "error";
      code: string;
    };

export type AssistantFeedbackValue =
  | "HELPFUL"
  | "NOT_HELPFUL";