using ClinicalBridge.EhrSimulator.Configuration;
using Microsoft.Extensions.Options;
using System.Net.Sockets;
using System.Text;

namespace ClinicalBridge.EhrSimulator.Services
{
    /// <summary>
    /// Provides TCP communication using the HL7 Minimal Lower Layer Protocol (MLLP).
    /// </summary>
    /// <remarks>
    /// <para>
    /// This service acts as the outbound HL7 transport client for the
    /// ClinicalBridge EHR Simulator.
    /// </para>
    /// <para>
    /// Responsibilities:
    /// </para>
    /// <list type="bullet">
    /// <item>Establish TCP connections to the HL7 middleware.</item>
    /// <item>Encode HL7 messages using UTF-8.</item>
    /// <item>Wrap outgoing messages in MLLP framing characters.</item>
    /// <item>Transmit HL7 messages asynchronously.</item>
    /// <item>Receive and validate MLLP-framed acknowledgments.</item>
    /// <item>Enforce response-size limits.</item>
    /// <item>Support request cancellation and configurable timeouts.</item>
    /// <item>Release network resources after each transaction.</item>
    /// </list>
    /// <para>
    /// Clinical data flow:
    /// EHR Simulator to MllpClient to HL7 Middleware.
    /// </para>
    /// <para>
    /// Acknowledgment flow:
    /// HL7 Middleware to MllpClient to EHR Simulator.
    /// </para>
    /// <para>
    /// This class handles message transport only. HL7 message generation,
    /// parsing, clinical validation, and database persistence are
    /// performed by other ClinicalBridge components.
    /// </para>
    /// <para>
    /// The current implementation uses standard TCP without transport-level
    /// encryption. Secure transport would require additional configuration.
    /// </para>
    /// </remarks>
    public sealed class MllpClient
    {
        // ---------------------------------------------------------
        // MLLP Framing Constants
        // ---------------------------------------------------------

        /// <summary>
        /// MLLP start-block character (0x0B).
        /// </summary>
        private const byte StartBlock = 0x0B;

        /// <summary>
        /// MLLP end-block character (0x1C).
        /// </summary>
        private const byte EndBlock = 0x1C;

        /// <summary>
        /// MLLP carriage-return character (0x0D).
        /// </summary>
        private const byte CarriageReturn = 0x0D;

        // ---------------------------------------------------------
        // Response Size Limit
        // ---------------------------------------------------------

        /// <summary>
        /// Maximum permitted acknowledgment payload size in bytes.
        /// </summary>
        /// <remarks>
        /// The maximum response size is 1 MiB.
        ///
        /// This limit protects the client from accumulating
        /// excessively large acknowledgment payloads.
        /// </remarks>
        private const int MaxResponseBytes = 1024 * 1024;

        // ---------------------------------------------------------
        // Client Configuration
        // ---------------------------------------------------------

        /// <summary>
        /// Configured MLLP connection settings.
        /// </summary>
        /// <remarks>
        /// Settings include the middleware hostname, TCP port,
        /// and request timeout.
        /// </remarks>
        private readonly MllpOptions _options;

        // ---------------------------------------------------------
        // Constructor
        // ---------------------------------------------------------

        /// <summary>
        /// Initializes the MLLP client using configured connection options.
        /// </summary>
        /// <param name="options">
        /// MLLP connection settings supplied through the
        /// ASP.NET Core options pattern.
        /// </param>
        /// <remarks>
        /// The constructor stores the configured options.
        ///
        /// No TCP connection is established until SendAsync
        /// is invoked.
        /// </remarks>
        public MllpClient(IOptions<MllpOptions> options)
        {
            _options = options.Value;
        }

        // ---------------------------------------------------------
        // HL7 Message Transmission
        // ---------------------------------------------------------

        /// <summary>
        /// Sends an HL7 message to the middleware and receives its acknowledgment.
        /// </summary>
        /// <param name="hl7Message">
        /// Raw HL7 message to transmit.
        /// </param>
        /// <param name="cancellationToken">
        /// Optional cancellation token used to cancel the operation.
        /// </param>
        /// <returns>
        /// A task containing the decoded HL7 acknowledgment message.
        /// </returns>
        /// <exception cref="ArgumentException">
        /// Thrown when the HL7 message is null, empty, or whitespace.
        /// </exception>
        /// <exception cref="IOException">
        /// Thrown when the connection closes before a complete
        /// acknowledgment is received or another I/O error occurs.
        /// </exception>
        /// <exception cref="InvalidDataException">
        /// Thrown when the acknowledgment has an invalid frame
        /// terminator or exceeds the configured size limit.
        /// </exception>
        /// <exception cref="OperationCanceledException">
        /// Thrown when the operation is canceled or its timeout expires.
        /// </exception>
        /// <remarks>
        /// <para>
        /// Processing sequence:
        /// </para>
        /// <list type="number">
        /// <item>Validate the outgoing HL7 message.</item>
        /// <item>Create a linked cancellation token with a timeout.</item>
        /// <item>Connect to the configured middleware TCP endpoint.</item>
        /// <item>Encode the HL7 message using UTF-8.</item>
        /// <item>Construct the MLLP message frame.</item>
        /// <item>Transmit the framed message.</item>
        /// <item>Read the middleware acknowledgment.</item>
        /// <item>Validate the acknowledgment frame boundaries.</item>
        /// <item>Enforce the maximum response size.</item>
        /// <item>Decode and return the acknowledgment.</item>
        /// </list>
        /// <para>
        /// This method establishes a new TCP connection for each
        /// transmission and closes it when processing completes.
        /// </para>
        /// <para>
        /// The returned acknowledgment is not interpreted to determine
        /// whether the HL7 application accepted or rejected the message.
        /// The calling component is responsible for inspecting MSA-1.
        /// </para>
        /// <para>
        /// Automatic retries are not implemented.
        /// </para>
        /// </remarks>
        public async Task<string> SendAsync(
            string hl7Message,
            CancellationToken cancellationToken = default)
        {
            // -----------------------------------------------------
            // Validate Outgoing HL7 Message
            // -----------------------------------------------------

            // Prevent transmission of null, empty, or
            // whitespace-only messages.

            ArgumentException.ThrowIfNullOrWhiteSpace(hl7Message);

            // -----------------------------------------------------
            // Configure Cancellation and Timeout
            // -----------------------------------------------------

            // Create a cancellation token linked to the caller's
            // cancellation token.
            //
            // The configured timeout applies to the overall
            // connection, transmission, and acknowledgment operation.

            using var timeout =
                CancellationTokenSource.CreateLinkedTokenSource(
                    cancellationToken
                );

            timeout.CancelAfter(
                TimeSpan.FromSeconds(_options.TimeoutSeconds)
            );

            // -----------------------------------------------------
            // Establish TCP Connection
            // -----------------------------------------------------

            // Create a TCP client and connect to the configured
            // HL7 middleware hostname and port.
            //
            // The connection supports cancellation and timeout.

            using var client = new TcpClient();

            await client.ConnectAsync(
                _options.Host,
                _options.Port,
                timeout.Token
            );

            // Obtain the network stream used for communication.
            await using NetworkStream stream = client.GetStream();

            // -----------------------------------------------------
            // Encode the HL7 Message
            // -----------------------------------------------------

            // Convert the HL7 message string into UTF-8 bytes.

            byte[] payload = Encoding.UTF8.GetBytes(hl7Message);

            // Allocate space for the HL7 payload and
            // three MLLP framing bytes:
            //
            //     StartBlock + Payload + EndBlock + CarriageReturn

            byte[] frame = new byte[payload.Length + 3];

            // -----------------------------------------------------
            // Construct the MLLP Frame
            // -----------------------------------------------------

            // Place the start-block character at the
            // beginning of the frame.

            frame[0] = StartBlock;

            // Copy the encoded HL7 payload immediately
            // after the start-block character.

            Buffer.BlockCopy(
                payload,
                0,
                frame,
                1,
                payload.Length
            );

            // Append the required MLLP frame terminators.

            frame[^2] = EndBlock;
            frame[^1] = CarriageReturn;

            // -----------------------------------------------------
            // Transmit the HL7 Message
            // -----------------------------------------------------

            // Write the complete framed message to the
            // middleware TCP connection.

            await stream.WriteAsync(frame, timeout.Token);

            // Flush the stream before waiting for a response.

            await stream.FlushAsync(timeout.Token);

            // -----------------------------------------------------
            // Initialize Acknowledgment Reception
            // -----------------------------------------------------

            // Accumulate the acknowledgment payload in memory.
            //
            // Framing characters are excluded from the
            // returned HL7 acknowledgment string.

            using var response = new MemoryStream();

            // Read incoming network data in 4096-byte chunks.

            byte[] buffer = new byte[4096];

            // Track whether the MLLP start block has
            // been encountered.

            bool started = false;

            // Track whether the MLLP end block has
            // been encountered.

            bool ended = false;

            // -----------------------------------------------------
            // Receive the MLLP Acknowledgment
            // -----------------------------------------------------

            // Continue reading until a complete acknowledgment
            // frame has been received.

            while (!ended)
            {
                int bytesRead = await stream.ReadAsync(
                    buffer,
                    timeout.Token
                );

                // -------------------------------------------------
                // Detect Premature Connection Closure
                // -------------------------------------------------

                // A zero-byte read indicates that the remote
                // endpoint closed the connection.
                //
                // If the acknowledgment is incomplete,
                // report an I/O error.

                if (bytesRead == 0)
                {
                    throw new IOException(
                        "Connection closed before receiving a complete MLLP ACK."
                    );
                }

                // -------------------------------------------------
                // Process Received Bytes
                // -------------------------------------------------

                for (int i = 0; i < bytesRead; i++)
                {
                    byte current = buffer[i];

                    // ---------------------------------------------
                    // Detect the Start Block
                    // ---------------------------------------------

                    // Ignore incoming bytes until the MLLP
                    // start-block character is encountered.
                    //
                    // This implementation does not reject
                    // unexpected bytes preceding the start block.

                    if (!started)
                    {
                        if (current == StartBlock)
                        {
                            started = true;
                        }

                        continue;
                    }

                    // ---------------------------------------------
                    // Detect the End Block
                    // ---------------------------------------------

                    // The end-block character indicates the
                    // end of the HL7 acknowledgment payload.
                    //
                    // It must be followed by a carriage return.

                    if (current == EndBlock)
                    {
                        ended = true;

                        // -----------------------------------------
                        // Terminator in the Current Buffer
                        // -----------------------------------------

                        // If another byte is available, verify
                        // that it is the required carriage return.

                        if (i + 1 < bytesRead)
                        {
                            if (buffer[i + 1] != CarriageReturn)
                            {
                                throw new InvalidDataException(
                                    "Invalid MLLP frame terminator."
                                );
                            }
                        }
                        else
                        {
                            // -------------------------------------
                            // Terminator in the Next Read
                            // -------------------------------------

                            // TCP may deliver the end block and
                            // carriage return in separate reads.
                            //
                            // Read one additional byte to verify
                            // the complete frame terminator.

                            byte[] terminator = new byte[1];

                            int count = await stream.ReadAsync(
                                terminator,
                                timeout.Token
                            );

                            if (count != 1 ||
                                terminator[0] != CarriageReturn)
                            {
                                throw new InvalidDataException(
                                    "Invalid MLLP frame terminator."
                                );
                            }
                        }

                        // The complete acknowledgment frame
                        // has been received.

                        break;
                    }

                    // ---------------------------------------------
                    // Accumulate Acknowledgment Payload
                    // ---------------------------------------------

                    // Store the current byte as part of the
                    // HL7 acknowledgment payload.

                    response.WriteByte(current);

                    // ---------------------------------------------
                    // Enforce Response Size Limit
                    // ---------------------------------------------

                    // Reject acknowledgment payloads exceeding
                    // the configured maximum of 1 MiB.

                    if (response.Length > MaxResponseBytes)
                    {
                        throw new InvalidDataException(
                            "MLLP response exceeds maximum allowed size."
                        );
                    }
                }
            }

            // -----------------------------------------------------
            // Decode and Return the Acknowledgment
            // -----------------------------------------------------

            // Convert the received acknowledgment bytes
            // into a UTF-8 string.
            //
            // The returned value contains the HL7 ACK message
            // without its MLLP framing characters.

            return Encoding.UTF8.GetString(
                response.ToArray()
            );
        }
    }
}