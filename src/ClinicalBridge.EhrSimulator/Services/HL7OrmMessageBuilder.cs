using ClinicalBridge.EhrSimulator.Models;

namespace ClinicalBridge.EhrSimulator.Services;

/// <summary>
/// Builds HL7 v2.5.1 ORM^O01 clinical order messages
/// for the ClinicalBridge EHR Simulator.
/// </summary>
/// <remarks>
/// <para>
/// This service converts a synthetic patient and clinical order
/// into an HL7-formatted order message.
/// </para>
/// <para>
/// ORM^O01 represents a general clinical order message used
/// to communicate order information between healthcare systems.
/// </para>
/// <para>
/// Responsibilities:
/// </para>
/// <list type="bullet">
/// <item>Validate patient and order information.</item>
/// <item>Verify that the order belongs to the supplied patient.</item>
/// <item>Generate a unique HL7 message control identifier.</item>
/// <item>Format message and order timestamps.</item>
/// <item>Construct MSH, PID, PV1, ORC, and OBR segments.</item>
/// <item>Combine segments into a carriage-return-delimited message.</item>
/// <item>Return the completed HL7 message for transmission.</item>
/// </list>
/// <para>
/// This class constructs HL7 messages but does not transmit them.
/// Transmission is handled separately by MllpClient.
/// </para>
/// <para>
/// The current implementation generates one clinical order per
/// ORM message. Multiple orders and repeating order groups
/// are not currently supported.
/// </para>
/// <para>
/// All clinical information is synthetic and intended exclusively
/// for development, testing, and demonstration.
/// </para>
/// </remarks>
public sealed class Hl7OrmMessageBuilder
{
    // ---------------------------------------------------------
    // HL7 ORM Message Construction
    // ---------------------------------------------------------

    /// <summary>
    /// Constructs an HL7 v2.5.1 ORM^O01 message for a patient
    /// and clinical laboratory order.
    /// </summary>
    /// <param name="patient">
    /// Patient associated with the clinical order.
    /// </param>
    /// <param name="order">
    /// Clinical order containing the order identifier,
    /// requested procedure, control code, status, and timestamp.
    /// </param>
    /// <returns>
    /// A complete HL7 ORM^O01 message containing MSH, PID,
    /// PV1, ORC, and OBR segments separated by carriage returns.
    /// </returns>
    /// <exception cref="ArgumentNullException">
    /// Thrown when the patient or order argument is null.
    /// </exception>
    /// <exception cref="ArgumentException">
    /// Thrown when the order's patient identifier does not
    /// match the supplied patient's identifier.
    /// </exception>
    /// <remarks>
    /// <para>
    /// Processing sequence:
    /// </para>
    /// <list type="number">
    /// <item>Validate the patient and order arguments.</item>
    /// <item>Verify the patient-to-order association.</item>
    /// <item>Generate HL7-formatted timestamps.</item>
    /// <item>Generate a unique message control identifier.</item>
    /// <item>Construct the message header (MSH).</item>
    /// <item>Construct patient identification (PID).</item>
    /// <item>Construct patient visit information (PV1).</item>
    /// <item>Construct order control information (ORC).</item>
    /// <item>Construct the observation request (OBR).</item>
    /// <item>Combine the segments into a complete HL7 message.</item>
    /// </list>
    /// <para>
    /// The generated message uses HL7 version 2.5.1.
    /// </para>
    /// <para>
    /// This implementation assumes that patient identifiers,
    /// names, and procedure descriptions are compatible with
    /// HL7 field encoding. General-purpose HL7 escaping
    /// is not performed here.
    /// </para>
    /// </remarks>
    public string BuildOrder(
        Patient patient,
        ClinicalOrder order)
    {
        // -----------------------------------------------------
        // Validate Required Arguments
        // -----------------------------------------------------

        // Both the patient and clinical order must exist
        // before constructing the HL7 message.

        ArgumentNullException.ThrowIfNull(patient);
        ArgumentNullException.ThrowIfNull(order);

        // -----------------------------------------------------
        // Validate Patient Association
        // -----------------------------------------------------

        // Ensure the clinical order references the same
        // patient identifier as the supplied Patient object.
        //
        // This prevents accidentally combining unrelated
        // synthetic patient and order information.

        if (order.PatientId != patient.PatientId)
        {
            throw new ArgumentException(
                "Order patient ID does not match the patient."
            );
        }

        // -----------------------------------------------------
        // Generate HL7 Message Timestamp
        // -----------------------------------------------------

        // Format the current UTC timestamp using:
        //
        //     YYYYMMDDHHMMSS
        //
        // This timestamp is included in MSH-7.

        string timestamp = DateTime.UtcNow.ToString(
            "yyyyMMddHHmmss"
        );

        // -----------------------------------------------------
        // Generate Order Timestamp
        // -----------------------------------------------------

        // Convert the order timestamp to UTC and format
        // it using the HL7 timestamp representation.
        //
        // The timestamp is included in ORC-9 as the
        // date and time of the order transaction.

        string orderTimestamp = order.OrderDateTime
            .ToUniversalTime()
            .ToString("yyyyMMddHHmmss");

        // -----------------------------------------------------
        // Generate Message Control Identifier
        // -----------------------------------------------------

        // Generate a GUID-based identifier for MSH-10.
        //
        // The N format removes GUID hyphens.
        //
        // This identifier distinguishes the HL7 message
        // from other messages transmitted by the simulator.

        string controlId = Guid.NewGuid().ToString("N");

        // -----------------------------------------------------
        // MSH: Message Header
        // -----------------------------------------------------

        // MSH identifies the sending and receiving systems,
        // message classification, control ID, and HL7 version.
        //
        // Important fields:
        //
        // MSH-1:  Field separator |
        // MSH-2:  Encoding characters ^~\&
        // MSH-3:  Sending application
        // MSH-4:  Sending facility
        // MSH-5:  Receiving application
        // MSH-6:  Receiving facility
        // MSH-7:  Message timestamp
        // MSH-9:  Message type ORM^O01^ORM_O01
        // MSH-10: Message control identifier
        // MSH-11: Processing ID
        // MSH-12: HL7 version
        //
        // P indicates production processing mode within
        // the HL7 header. ClinicalBridge itself remains
        // a synthetic demonstration environment.

        string msh =
            $"MSH|^~\\&|CLINICALBRIDGE|SIMHOSPITAL|" +
            $"RESEARCH|SIMLAB|{timestamp}||" +
            $"ORM^O01^ORM_O01|{controlId}|P|2.5.1";

        // -----------------------------------------------------
        // PID: Patient Identification
        // -----------------------------------------------------

        // PID contains the patient identifier and demographics.
        //
        // Important fields:
        //
        // PID-1: Set ID
        // PID-3: Patient identifier and assigning authority
        // PID-5: Patient name
        // PID-7: Date of birth
        // PID-8: Administrative sex
        //
        // MR identifies the patient identifier type.
        //
        // Patient names use the HL7 component separator (^)
        // between family and given names.

        string pid =
            $"PID|1||{patient.PatientId}^^^" +
            $"{patient.AssigningAuthority}^MR||" +
            $"{patient.LastName}^{patient.FirstName}||" +
            $"{patient.DateOfBirth:yyyyMMdd}|{patient.Sex}";

        // -----------------------------------------------------
        // PV1: Patient Visit
        // -----------------------------------------------------

        // PV1 provides patient visit information.
        //
        // PV1-1: Set ID
        // PV1-2: Patient class
        //
        // O represents an outpatient encounter.
        //
        // The simulator uses a simplified visit segment
        // without additional encounter details.

        string pv1 = "PV1|1|O";

        // -----------------------------------------------------
        // ORC: Common Order
        // -----------------------------------------------------

        // ORC communicates order control information.
        //
        // Important fields:
        //
        // ORC-1: Order control code
        // ORC-2: Placer order number
        // ORC-5: Order status
        // ORC-9: Date/time of transaction
        //
        // Common values:
        //
        // OrderControl:
        //     NW - New Order
        //
        // OrderStatus:
        //     IP - In Process
        //
        // The order identifier is generated by
        // OrderGenerator and represents the placer
        // order number assigned by the simulated EHR.
        //
        // Empty HL7 fields are represented by
        // consecutive pipe separators.

        string orc =
            $"ORC|{order.OrderControl}|" +
            $"{order.OrderId}|||{order.OrderStatus}||||" +
            $"{orderTimestamp}";

        // -----------------------------------------------------
        // OBR: Observation Request
        // -----------------------------------------------------

        // OBR identifies the requested laboratory procedure.
        //
        // Important fields:
        //
        // OBR-1: Set ID
        // OBR-2: Placer order number
        // OBR-4: Universal service identifier
        //
        // The universal service identifier contains:
        //
        //     ProcedureCode^ProcedureName^CodingSystem
        //
        // LN identifies the LOINC coding system when
        // supplied by the synthetic order generator.
        //
        // The same order identifier appears in ORC-2
        // and OBR-2 to associate the order control
        // information with the requested procedure.

        string obr =
            $"OBR|1|{order.OrderId}||" +
            $"{order.ProcedureCode}^{order.ProcedureName}^" +
            $"{order.CodingSystem}";

        // -----------------------------------------------------
        // Assemble the Complete HL7 Message
        // -----------------------------------------------------

        // HL7 segments are separated by carriage returns.
        //
        // The message contains:
        //
        //     MSH
        //     PID
        //     PV1
        //     ORC
        //     OBR
        //
        // A final carriage return terminates the last segment.
        //
        // MLLP framing is added separately by MllpClient.

        return string.Join(
            "\r",
            msh,
            pid,
            pv1,
            orc,
            obr
        ) + "\r";
    }
}