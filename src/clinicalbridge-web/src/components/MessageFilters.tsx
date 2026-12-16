export type MessageTypeFilter = "ALL" | "ADT" | "ORM" | "ORU";

interface MessageFiltersProps {
  search: string;
  messageType: MessageTypeFilter;
  onSearchChange: (value: string) => void;
  onMessageTypeChange: (value: MessageTypeFilter) => void;
}

export default function MessageFilters({
  search,
  messageType,
  onSearchChange,
  onMessageTypeChange,
}: MessageFiltersProps) {
  return (
    <div className="message-filters">
      <label>
        Search Messages
        <input
          type="search"
          value={search}
          onChange={(event) =>
            onSearchChange(event.target.value)
          }
          placeholder="Patient name, ID, or control ID"
        />
      </label>

      <label>
        Message Type
        <select
          value={messageType}
          onChange={(event) =>
            onMessageTypeChange(
              event.target.value as MessageTypeFilter
            )
          }
        >
          <option value="ALL">All Messages</option>
          <option value="ADT">ADT</option>
          <option value="ORM">ORM</option>
          <option value="ORU">ORU</option>
        </select>
      </label>
    </div>
  );
}