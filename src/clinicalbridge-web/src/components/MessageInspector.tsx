import type { ClinicalMessageDetail } from "../api/researchApi";

interface MessageInspectorProps {
  message: ClinicalMessageDetail | null;
  loading: boolean;
  error: string | null;
}

export default function MessageInspector({
  message,
  loading,
  error,
}: MessageInspectorProps) {
  if (loading) {
    return <p>Loading message details...</p>;
  }

  if (error) {
    return <p role="alert">{error}</p>;
  }

  if (!message) {
    return <p>Select a clinical message to inspect.</p>;
  }

  return (
    <section aria-label="Message inspector">
      <h2>Message Inspector</h2>

      <h3>Message Information</h3>

      <dl>
        <dt>Message ID</dt>
        <dd>{message.id}</dd>

        <dt>Control ID</dt>
        <dd>{message.message_control_id}</dd>

        <dt>Message Type</dt>
        <dd>
          {message.message_type}^{message.trigger_event}
        </dd>

        <dt>Source</dt>
        <dd>
          {message.source_system} / {message.source_facility}
        </dd>

        <dt>Processed</dt>
        <dd>
          {new Date(message.processed_at).toLocaleString()}
        </dd>
      </dl>

      <h3>Patient</h3>

      <dl>
        <dt>Patient ID</dt>
        <dd>{message.patient.patient_id}</dd>

        <dt>Name</dt>
        <dd>
          {message.patient.first_name} {message.patient.last_name}
        </dd>

        <dt>Date of Birth</dt>
        <dd>{message.patient.date_of_birth ?? "Unknown"}</dd>

        <dt>Sex</dt>
        <dd>{message.patient.sex ?? "Unknown"}</dd>
      </dl>

      <h3>Original HL7 Message</h3>

      <pre>
        <code>
          {message.raw_message.replace(/\r/g, "\n")}
        </code>
      </pre>

      <h3>Normalized Research Data</h3>

      <pre>
        <code>
          {JSON.stringify(message.normalized_data, null, 2)}
        </code>
      </pre>
    </section>
  );
}