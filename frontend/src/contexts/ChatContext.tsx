import {
  createContext,
  useCallback,
  useContext,
  useReducer,
  useRef,
  type ReactNode,
} from "react";
import {
  replayCachedChat,
  streamChat,
  type StreamHandlers,
} from "../services/orchestratorApi";
import {
  chatReducer,
  initialChatState,
  type ChatState,
} from "../reducers/chatReducer";

interface ChatContextValue {
  state: ChatState;
  handleSubmit: (
    message: string,
    options?: { replaySessionDir?: string | null; cachedCaseId?: string | null },
  ) => void;
  handleReset: () => void;
  handleStop: () => void;
  toggleCard: (cardId: string) => void;
}

const ChatContext = createContext<ChatContextValue | null>(null);

export function ChatProvider({ children }: { children: ReactNode }) {
  const [state, dispatch] = useReducer(chatReducer, initialChatState);
  const abortRef = useRef<AbortController | null>(null);

  const handleSubmit = useCallback(
    (
      message: string,
      options?: {
        replaySessionDir?: string | null;
        cachedCaseId?: string | null;
      },
    ) => {
      const text = message.trim();
      if (!text || state.isStreaming) return;
      dispatch({ type: "USER_SUBMIT", content: text });
      dispatch({ type: "STREAM_START" });
      const handlers: StreamHandlers = {
        onEvent: (event) => dispatch({ type: "SSE_EVENT", event }),
        onError: (err) =>
          dispatch({ type: "STREAM_ERROR", error: err.message }),
        onDone: () => dispatch({ type: "STREAM_DONE" }),
      };
      const controller = options?.cachedCaseId
        ? replayCachedChat(options.cachedCaseId, handlers)
        : streamChat(
            {
              message: text,
              session_id: state.sessionId ?? undefined,
              replay_session_dir: options?.replaySessionDir ?? null,
            },
            handlers,
          );
      abortRef.current = controller;
    },
    [state.isStreaming, state.sessionId],
  );

  const handleReset = useCallback(() => {
    if (abortRef.current) abortRef.current.abort();
    abortRef.current = null;
    dispatch({ type: "RESET" });
  }, []);

  const handleStop = useCallback(() => {
    if (abortRef.current) abortRef.current.abort();
    abortRef.current = null;
  }, []);

  const toggleCard = useCallback((cardId: string) => {
    dispatch({ type: "TOGGLE_CARD", cardId });
  }, []);

  return (
    <ChatContext.Provider
      value={{ state, handleSubmit, handleReset, handleStop, toggleCard }}
    >
      {children}
    </ChatContext.Provider>
  );
}

export function useChat(): ChatContextValue {
  const ctx = useContext(ChatContext);
  if (!ctx) throw new Error("useChat must be used inside ChatProvider");
  return ctx;
}
