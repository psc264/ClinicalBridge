using ClinicalBridge.EhrSimulator.Models;

namespace ClinicalBridge.EhrSimulator.Services;

/// <summary>
/// Builds HL7 v2.5.1 ORU^R01 laboratory observation messages
/// for the ClinicalBridge EHR Simulator.
/// </summary>
/// <remarks>
/// <para>
/// This service converts a synthetic patient and clinical laboratory
/// result into an HL7-formatted observation message.
/// </para>
/// <para>
/// ORU^R01 represents an unsolicited transmission of clinical
/// observation results.
/// </para>
/// <para>
/// Responsibilities:
/// </para>
/// <list type="bullet">
/// <item>Validate patient and result information.</item>
/// <item>Verify that the result belongs to the supplied patient.</item>
/// <item>Generate a unique HL7 message control identifier.</item>
/// <item>Format timestamps for HL7 message fields.</item>
/// <item>Construct MSH, PID, PV1, OBR, and OBX segments.</item>
/// <item>Combine segments into a carriage-return-delimited message.</item>
/// <item>Return the completed HL7 message for transmission.</item>
/// </list>
/// <para>
/// This class constructs HL7 messages but does not transmit them.
/// Transmission is handled separately by MllpClient.
/// </para>
/// <para>
/// The current implementation generates one laboratory observation
/// per ORU message. Multiple observations and repeating order
/// groups are not currently supported.
/// </para>
/// <para>
/// All clinical information is synthetic and intended exclusively
/// for development, testing, and demonstration.
/// </para>
/// </remarks>
public sealed class Hl7OruMessageBuilder
{
    // ---------------------------------------------------------
    // HL7 ORU Message Construction
    // ---------------------------------------------------------

    /// <summary>
    /// Constructs an HL7 v2.5.1 ORU^R01 message for a patient
    /// and laboratory result.
    /// </summary>
    /// <param name="patient">
    /// Patient associated with the laboratory observation.
    /// </param>
    /// <param name="result">
    /// Clinical laboratory result containing the observation
    /// identifier, value, units, reference range, and status.
    /// </param>
    /// <returns>
    /// A complete HL7 ORU^R01 message containing MSH, PID,
    /// PV1, OBR, and OBX segments separated by carriage returns.
    /// </returns>
    /// <exception cref="ArgumentNullException">
    /// Thrown when the patient or result argument is null.
    /// </exception>
    /// <exception cref="ArgumentException">
    /// Thrown when the result's patient identifier does not
    /// match the supplied patient's identifier.
    /// </exception>
    /// <remarks>
    /// <para>
    /// Processing sequence:
    /// </para>
    /// <list type="number">
    /// <item>Validate the patient and result arguments.</item>
    /// <item>Verify the patient-to-result association.</item>
    /// <item>Generate HL7-formatted timestamps.</item>
    /// <item>Generate a unique message control identifier.</item>
    /// <item>Construct the message header (MSH).</item>
    /// <item>Construct patient identification (PID).</item>
    /// <item>Construct patient visit information (PV1).</item>
    /// <item>Construct the observation request (OBR).</item>
    /// <item>Construct the observation result (OBX).</item>
    /// <item>Combine the segments into a complete HL7 message.</item>
    /// </list>
    /// <para>
    /// The generated message uses HL7 version 2.5.1.
    /// </para>
    /// <para>
    /// This implementation assumes that patient names, identifiers,
    /// and observation values are compatible with HL7 field encoding.
    /// General-purpose HL7 escaping is not performed here.
    /// </para>
    /// </remarks>
    public string BuildResult(
        Patient patient,
        ClinicalResult result)
    {
        // -----------------------------------------------------
        // Validate Required Arguments
        // -----------------------------------------------------

        // Both the patient and laboratory result must exist
        // before constructing the HL7 message.

        ArgumentNullException.ThrowIfNull(patient);
        ArgumentNullException.ThrowIfNull(result);

        // -----------------------------------------------------
        // Validate Patient Association
        // -----------------------------------------------------

        // Ensure the laboratory result references the same
        // patient identifier as the supplied Patient object.
        //
        // This prevents accidentally combining unrelated
        // synthetic patient and result information.

        if (result.PatientId != patient.PatientId)
        {
            throw new ArgumentException(
                "Result patient ID does not match the patient."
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
        // Generate Observation Timestamp
        // -----------------------------------------------------

        // Convert the observation timestamp to UTC and
        // format it for inclusion in the OBR segment.
        //
        // The timestamp represents the observation date
        // and time supplied by ClinicalResult.

        string observationTimestamp = result.ObservationDateTime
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
        // MSH-9:  Message type ORU^R01^ORU_R01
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
            $"ORU^R01^ORU_R01|{controlId}|P|2.5.1";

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
        // OBR: Observation Request
        // -----------------------------------------------------

        // OBR identifies the laboratory order associated
        // with the observation.
        //
        // Important fields:
        //
        // OBR-1: Set ID
        // OBR-2: Placer order number
        // OBR-4: Universal service identifier
        // OBR-7: Observation date/time
        //
        // The universal service identifier contains:
        //
        //     ProcedureCode^ProcedureName^CodingSystem
        //
        // LN identifies the LOINC coding system when
        // supplied by the synthetic result generator.
        //
        // The order identifier is generated independently
        // by the result generator and is not necessarily
        // associated with a previously transmitted ORM.

        string obr =
            $"OBR|1|{result.OrderId}||" +
            $"{result.ProcedureCode}^{result.ProcedureName}^" +
            $"{result.CodingSystem}||" +
            $"{observationTimestamp}";

        // -----------------------------------------------------
        // OBX: Observation Result
        // -----------------------------------------------------

        // OBX contains the actual laboratory observation.
        //
        // Important fields:
        //
        // OBX-1:  Set ID
        // OBX-2:  Value type
        // OBX-3:  Observation identifier
        // OBX-5:  Observation value
        // OBX-6:  Units
        // OBX-7:  Reference range
        // OBX-8:  Abnormal-result flag
        // OBX-11: Observation result status
        //
        // Common values:
        //
        // ValueType:
        //     NM - Numeric
        //
        // AbnormalFlag:
        //     N - Normal
        //     H - High
        //     L - Low
        //
        // ResultStatus:
        //     F - Final
        //
        // Reference ranges and abnormal-result flags
        // are generated for demonstration purposes.
        //
        // They do not represent clinical interpretation.

        string obx =
            $"OBX|1|{result.ValueType}|" +
            $"{result.ProcedureCode}^{result.ProcedureName}^" +
            $"{result.CodingSystem}||" +
            $"{result.Value}|{result.Units}|" +
            $"{result.ReferenceRange}|{result.AbnormalFlag}||" +
            $"|{result.ResultStatus}";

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
        //     OBR
        //     OBX
        //
        // A final carriage return terminates the last segment.
        //
        // MLLP framing is added separately by MllpClient.

        return string.Join(
            "\r",
            msh,
            pid,
            pv1,
            obr,
            obx
        ) + "\r";
    }
}