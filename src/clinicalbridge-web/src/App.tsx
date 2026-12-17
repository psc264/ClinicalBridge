import { useEffect, useState } from "react";

import {
  researchApi,
  type ClinicalMessageSummary,
  type ClinicalMessageDetail,
} from "./api/researchApi";
import MessageList from "./components/MessageList";
import MessageInspector from "./components/MessageInspector";
import { ehrApi } from "./api/ehrApi";
import MessageFilters, {
  type MessageTypeFilter,
} from "./components/MessageFilters";

import "./App.css";

type Hl7MessageType = "ADT" | "ORM" | "ORU";

export default function App() {
  const [messages, setMessages] = useState<ClinicalMessageSummary[]>([]);
  const [page, setPage] = useState(1);
  const [pageSize] = useState(25);
  const [totalMessages, setTotalMessages] = useState(0);
  const [totalPages, setTotalPages] = useState(0);
  const [refreshKey, setRefreshKey] = useState(0);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [selectedMessage, setSelectedMessage] = useState<ClinicalMessageDetail | null>(null);
  const [sending, setSending] = useState(false);
  const [sendError, setSendError] = useState<string | null>(null);
  const [sendStatus, setSendStatus] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [messageType, setMessageType] = useState<MessageTypeFilter>("ALL");

  const [listLoading, setListLoading] = useState(true);
  const [detailLoading, setDetailLoading] = useState(false);
  const [listError, setListError] = useState<string | null>(null);
  const [detailError, setDetailError] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();

    async function loadMessages() {
      try {
        const data = await researchApi.getMessagesPage(
          page,
          pageSize,
          search,
          messageType,
          controller.signal
        );

        setMessages(data.items);
        setTotalMessages(data.total);
        setTotalPages(data.total_pages);
        setListError(null);
      } catch (error) {
        if (controller.signal.aborted) return;

        setListError(
          error instanceof Error
            ? error.message
            : "Failed to load messages"
        );
      } finally {
        if (!controller.signal.aborted) {
          setListLoading(false);
        }
      }
    }

    void loadMessages();

    return () => controller.abort();

  }, [refreshKey, page, pageSize, search, messageType]);

  useEffect(() => {
    if (selectedId === null) {
      setSelectedMessage(null);
      setDetailLoading(false);
      return;
    }

    const controller = new AbortController();

    async function loadMessage() {
      setDetailLoading(true);
      setDetailError(null);
      setSelectedMessage(null);

      try {
        const data = await researchApi.getMessage(
          selectedId!,
          controller.signal
        );

        setSelectedMessage(data);
      } catch (error) {
        if (controller.signal.aborted) return;

        setDetailError(
          error instanceof Error
            ? error.message
            : "Failed to load message"
        );
      } finally {
        if (!controller.signal.aborted) {
          setDetailLoading(false);
        }
      }
    }

    void loadMessage();

    return () => controller.abort();
  }, [selectedId]);

  async function handleSendMessage(type: Hl7MessageType) {
    setSending(true);
    setSendError(null);
    setSendStatus(null);

    try {
      const result =
        type === "ADT"
          ? await ehrApi.sendAdmission()
          : type === "ORM"
            ? await ehrApi.sendOrder()
            : await ehrApi.sendResult();

      const ack = result.acknowledgment
        .split("\r")
        .find((segment) => segment.startsWith("MSA|"));

      if (!ack?.startsWith("MSA|AA|")) {
        throw new Error(
          `HL7 message was not accepted: ${ack ?? "No acknowledgment"}`
        );
      }

      setSendStatus(
        `${type} accepted for ${result.patient.firstName} ${result.patient.lastName}`
      );

      setSelectedId(null);
      setSelectedMessage(null);
      setDetailError(null);

      setListLoading(true);
      setRefreshKey((current) => current + 1);
    } catch (error) {
      setSendError(
        error instanceof Error
          ? error.message
          : `Failed to send ${type} message`
      );
    } finally {
      setSending(false);
    }
  }

  return (
    <main className="dashboard">
      <header>
        <h1>ClinicalBridge</h1>
        <p>Healthcare Interoperability & Data Pipeline</p>
      </header>
      <section className="application-overview">
  <h2>About ClinicalBridge</h2>

  <p>
    ClinicalBridge demonstrates healthcare interoperability
    through simulated HL7 v2.5.1 message exchange between
    an EHR and an external research platform.
  </p>

  <p className="demo-disclaimer">
    <strong>Demo:</strong> All clinical data is synthetic.
    Records are stored in a shared demonstration database.
  </p>

  <details className="overview-details">
    <summary>Learn more about the simulation</summary>

    <div className="overview-details-content">
      <p>
        ClinicalBridge demonstrates HL7 message generation,
        MLLP transmission, parsing, validation, transformation,
        and persistent PostgreSQL storage.
      </p>

      <h3>Explore the Simulation</h3>

      <ul>
        <li>
          <strong>ADT:</strong> Simulate a patient admission.
        </li>
        <li>
          <strong>ORM:</strong> Generate and transmit a clinical order.
        </li>
        <li>
          <strong>ORU:</strong> Generate and transmit a laboratory result.
        </li>
      </ul>

      <p>
        Select a clinical message to inspect its original HL7
        content and normalized research data.
      </p>
      <p>
        <a
          href="https://github.com/psc264/ClinicalBridge"
          target="_blank"
          rel="noopener noreferrer"
          className="github-link"
        >
          View source code on GitHub
        </a>
      </p>
    </div>
  </details>
</section>

      <div className="dashboard-content">
        <div className="message-list-panel">
          <div className="pagination-summary">
            <span>
              Total HL7 Messages: {totalMessages}
            </span>

            <span>
              Page {page} of {Math.max(1, totalPages)}
            </span>
          </div>
          <div className="message-toolbar">
            <button
              type="button"
              onClick={() => void handleSendMessage("ADT")}
              disabled={sending}
            >
              Generate ADT
            </button>

            <button
              type="button"
              onClick={() => void handleSendMessage("ORM")}
              disabled={sending}
            >
              Generate ORM
            </button>

            <button
              type="button"
              onClick={() => void handleSendMessage("ORU")}
              disabled={sending}
            >
              Generate ORU
            </button>

            <button
              type="button"
              onClick={() => {
                setSendStatus(null);
                setSendError(null);

                setSelectedId(null);
                setSelectedMessage(null);
                setDetailError(null);
                setDetailLoading(false);

                setPage(1);
                setListLoading(true);
                setRefreshKey((current) => current + 1);
              }}
              disabled={listLoading}
            >
              {listLoading ? "Refreshing..." : "Refresh Messages"}
            </button>
          </div>

          <div className="message-status" aria-live="polite">
            {sendStatus && (
              <p className="success-message">{sendStatus}</p>
            )}

            {sendError && (
              <p className="error-message" role="alert">
                {sendError}
              </p>
            )}
          </div>
          <MessageFilters
            search={search}
            messageType={messageType}
            onSearchChange={(value) => {
              setPage(1);
              setListLoading(true);
              setSearch(value);
            }}
            onMessageTypeChange={(value) => {
              setPage(1);
              setListLoading(true);
              setMessageType(value);
            }}
          />
          <div className="message-results" aria-busy={listLoading}>
            {listLoading && (
              <p className="loading-indicator" role="status">
                Loading clinical messages...
              </p>
            )}

            {listError ? (
              <p role="alert">{listError}</p>
            ) : (
              <>
                <MessageList
                  messages={messages}
                  selectedId={selectedId}
                  onSelect={setSelectedId}
                  hasStoredMessages={totalMessages > 0}
                  page={page}
                  pageSize={pageSize}
                  totalMessages={totalMessages}
                />

                <div className="pagination-controls">
                  <button
                    type="button"
                    disabled={page <= 1 || listLoading}
                    onClick={() => {
                      setSelectedId(null);
                      setSelectedMessage(null);
                      setDetailError(null);
                      setListLoading(true);
                      setPage((current) => Math.max(1, current - 1));
                    }}
                  >
                    Previous
                  </button>

                  <span>
                    Page {page} of {Math.max(1, totalPages)}
                  </span>

                  <button
                    type="button"
                    disabled={page >= totalPages || listLoading}
                    onClick={() => {
                      setSelectedId(null);
                      setSelectedMessage(null);
                      setDetailError(null);
                      setListLoading(true);
                      setPage((current) => current + 1);
                    }}
                  >
                    Next
                  </button>
                </div>
              </>
            )}
          </div>
        </div>

        <div className="message-detail-panel">
          <MessageInspector
            message={selectedMessage}
            loading={detailLoading}
            error={detailError}
          />
        </div>
      </div>
    </main>
  );
}