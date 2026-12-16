import type { ClinicalMessageSummary } from "../api/researchApi";

interface MessageListProps {
  messages: ClinicalMessageSummary[];
  selectedId: number | null;
  onSelect: (id: number) => void;
  hasStoredMessages: boolean;
  page: number;
  pageSize: number;
  totalMessages: number;
}

function getMessageDescription(
  message: ClinicalMessageSummary
): string {
  switch (message.message_type) {
    case "ADT":
      return "Patient Admission";

    case "ORM":
      return "Clinical Order";

    case "ORU":
      return "Laboratory Result";

    default:
      return "Clinical Message";
  }
}

export default function MessageList({
  messages,
  selectedId,
  onSelect,
  hasStoredMessages,
  page,
  pageSize,
  totalMessages,
}: MessageListProps) {
  const startRecord =
  messages.length === 0
    ? 0
    : (page - 1) * pageSize + 1;

const endRecord =
  messages.length === 0 ? 0 : startRecord + messages.length - 1;
  if (messages.length === 0) {
    return (
      <section aria-label="Clinical messages">
        <h2>Clinical Messages</h2>
        <p className="empty-message" role="status">
          {hasStoredMessages
            ? "No messages match your current filters. Try another search or message type."
            : "No clinical messages yet. Use Generate ADT, ORM, or ORU to begin the simulation."}
        </p>
      </section>
    );
  }

  return (
    <section aria-label="Clinical messages">
      <h2>Clinical Messages</h2>
      <p className="message-count">Showing {startRecord}–{endRecord} of {totalMessages} messages</p>
      <div className="message-table-container">
        <table>
          <thead>
            <tr>
              <th>Patient</th>
              <th>Message</th>
              <th>Description</th>
              <th>Source</th>
              <th>Received</th>
            </tr>
          </thead>

          <tbody>
            {messages.map((message) => (
              <tr key={message.id}>
                <td>
                  <button
                    type="button"
                    onClick={() => onSelect(message.id)}
                    aria-pressed={selectedId === message.id}
                  >
                    {message.patient_name || message.patient_id}
                  </button>
                </td>
                <td>{message.message_type}^{message.trigger_event}</td>
                <td>{getMessageDescription(message)}</td>
                <td>{message.source_system}</td>
                <td>{new Date(message.processed_at).toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}