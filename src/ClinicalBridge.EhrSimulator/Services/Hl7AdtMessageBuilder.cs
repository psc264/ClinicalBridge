using System.Globalization;
using ClinicalBridge.EhrSimulator.Models;

namespace ClinicalBridge.EhrSimulator.Services
{
    /// <summary>
    /// Builds HL7 v2.5.1 ADT^A01 patient admission messages
    /// for the ClinicalBridge EHR Simulator.
    /// </summary>
    /// <remarks>
    /// <para>
    /// This service converts a synthetic patient record into an
    /// HL7-formatted admission message.
    /// </para>
    /// <para>
    /// ADT^A01 represents a patient admission event and is used
    /// to communicate patient demographic and visit information.
    /// </para>
    /// <para>
    /// Responsibilities:
    /// </para>
    /// <list type="bullet">
    /// <item>Validate the supplied patient.</item>
    /// <item>Generate a unique HL7 message control identifier.</item>
    /// <item>Format timestamps using invariant culture.</item>
    /// <item>Escape reserved HL7 encoding characters.</item>
    /// <item>Construct MSH, EVN, PID, and PV1 segments.</item>
    /// <item>Combine segments into a carriage-return-delimited message.</item>
    /// <item>Return the completed HL7 message for transmission.</item>
    /// </list>
    /// <para>
    /// This class constructs HL7 messages but does not transmit them.
    /// Transmission is handled separately by MllpClient.
    /// </para>
    /// <para>
    /// All patient information is synthetic and intended exclusively
    /// for development, testing, and demonstration.
    /// </para>
    /// </remarks>
    public sealed class Hl7AdtMessageBuilder
    {
        // ---------------------------------------------------------
        // HL7 ADT Message Construction
        // ---------------------------------------------------------

        /// <summary>
        /// Constructs an HL7 v2.5.1 ADT^A01 admission message
        /// for the specified patient.
        /// </summary>
        /// <param name="patient">
        /// Patient whose demographic information will be included
        /// in the admission message.
        /// </param>
        /// <returns>
        /// A complete HL7 ADT^A01 message containing MSH, EVN,
        /// PID, and PV1 segments separated by carriage returns.
        /// </returns>
        /// <exception cref="ArgumentNullException">
        /// Thrown when the supplied patient is null.
        /// </exception>
        /// <remarks>
        /// <para>
        /// Processing sequence:
        /// </para>
        /// <list type="number">
        /// <item>Validate the patient argument.</item>
        /// <item>Generate the message timestamp.</item>
        /// <item>Generate a unique message control identifier.</item>
        /// <item>Construct the message header (MSH).</item>
        /// <item>Construct the admission event segment (EVN).</item>
        /// <item>Escape patient demographic fields.</item>
        /// <item>Construct patient identification (PID).</item>
        /// <item>Construct patient visit information (PV1).</item>
        /// <item>Combine the segments into a complete HL7 message.</item>
        /// </list>
        /// <para>
        /// The generated message uses HL7 version 2.5.1.
        /// </para>
        /// <para>
        /// This implementation generates a simplified inpatient
        /// admission message without detailed encounter information.
        /// </para>
        /// </remarks>
        public string BuildAdmission(Patient patient)
        {
            // -----------------------------------------------------
            // Validate Required Patient
            // -----------------------------------------------------

            // A patient must exist before an admission message
            // can be constructed.

            ArgumentNullException.ThrowIfNull(patient);

            // -----------------------------------------------------
            // Generate HL7 Message Timestamp
            // -----------------------------------------------------

            // Format the current UTC timestamp as:
            //
            //     YYYYMMDDHHMMSS
            //
            // InvariantCulture ensures consistent formatting
            // regardless of the host operating system's locale.
            //
            // The timestamp is used in MSH-7 and EVN-2.

            string timestamp = DateTime.UtcNow.ToString(
                "yyyyMMddHHmmss",
                CultureInfo.InvariantCulture
            );

            // -----------------------------------------------------
            // Generate Message Control Identifier
            // -----------------------------------------------------

            // Generate a GUID-based identifier for MSH-10.
            //
            // The N format removes GUID hyphens.
            //
            // The identifier allows the receiving system
            // to distinguish this message from other messages.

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
            // MSH-9:  Message type ADT^A01^ADT_A01
            // MSH-10: Message control identifier
            // MSH-11: Processing ID
            // MSH-12: HL7 version
            //
            // P indicates production processing mode in the
            // HL7 header. ClinicalBridge itself remains
            // a synthetic demonstration environment.

            string msh =
                $@"MSH|^~\&|CLINICALBRIDGE|SIMHOSPITAL|RESEARCH|SIMLAB|{timestamp}||ADT^A01^ADT_A01|{controlId}|P|2.5.1";

            // -----------------------------------------------------
            // EVN: Event Information
            // -----------------------------------------------------

            // EVN identifies the admission event.
            //
            // EVN-1: Event type code
            // EVN-2: Recorded date/time
            //
            // A01 represents a patient admission.

            string evn = $"EVN|A01|{timestamp}";

            // -----------------------------------------------------
            // Escape Patient Demographic Fields
            // -----------------------------------------------------

            // HL7 reserves certain characters for message
            // structure and component separation.
            //
            // Patient demographic values are escaped before
            // being inserted into the PID segment.
            //
            // This prevents reserved characters within patient
            // data from being interpreted as field delimiters.

            string patientId = Escape(patient.PatientId);
            string authority = Escape(patient.AssigningAuthority);
            string lastName = Escape(patient.LastName);
            string firstName = Escape(patient.FirstName);

            // -----------------------------------------------------
            // Format Patient Date of Birth
            // -----------------------------------------------------

            // Convert DateOnly into the HL7 date format:
            //
            //     YYYYMMDD
            //
            // InvariantCulture ensures consistent formatting.

            string dateOfBirth = patient.DateOfBirth.ToString(
                "yyyyMMdd",
                CultureInfo.InvariantCulture
            );

            // -----------------------------------------------------
            // PID: Patient Identification
            // -----------------------------------------------------

            // PID contains patient identifiers and demographics.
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
            // Patient names use the component separator (^)
            // between family and given names.
            //
            // The patient fields are escaped to preserve
            // the HL7 message structure.

            string pid =
                $"PID|1||{patientId}^^^{authority}^MR||" +
                $"{lastName}^{firstName}||{dateOfBirth}|" +
                $"{Escape(patient.Sex)}";

            // -----------------------------------------------------
            // PV1: Patient Visit
            // -----------------------------------------------------

            // PV1 provides information about the patient visit.
            //
            // PV1-1: Set ID
            // PV1-2: Patient class
            //
            // I represents an inpatient encounter.
            //
            // This simulator uses a simplified visit segment
            // without location, provider, or encounter details.

            string pv1 = "PV1|1|I";

            // -----------------------------------------------------
            // Assemble the Complete HL7 Message
            // -----------------------------------------------------

            // HL7 segments are separated by carriage returns.
            //
            // The message contains:
            //
            //     MSH
            //     EVN
            //     PID
            //     PV1
            //
            // A final carriage return terminates the last segment.
            //
            // MLLP framing is added separately by MllpClient.

            return string.Join(
                "\r",
                msh,
                evn,
                pid,
                pv1
            ) + "\r";
        }

        // ---------------------------------------------------------
        // HL7 Field Escaping
        // ---------------------------------------------------------

        /// <summary>
        /// Escapes reserved HL7 encoding characters within a field value.
        /// </summary>
        /// <param name="value">
        /// Original field value to escape.
        /// </param>
        /// <returns>
        /// A string in which reserved HL7 characters have been
        /// replaced with their corresponding HL7 escape sequences.
        /// </returns>
        /// <exception cref="ArgumentNullException">
        /// Thrown when the supplied value is null.
        /// </exception>
        /// <remarks>
        /// <para>
        /// HL7 uses reserved characters to separate fields,
        /// components, repetitions, and subcomponents.
        /// </para>
        /// <para>
        /// The following substitutions are performed:
        /// </para>
        /// <list type="bullet">
        /// <item>Backslash becomes \E\.</item>
        /// <item>Pipe becomes \F\.</item>
        /// <item>Caret becomes \S\.</item>
        /// <item>Tilde becomes \R\.</item>
        /// <item>Ampersand becomes \T\.</item>
        /// </list>
        /// <para>
        /// Backslashes are escaped first to avoid modifying
        /// the escape sequences introduced by later replacements.
        /// </para>
        /// <para>
        /// This helper handles the standard encoding characters
        /// used by the current simulator. It is not a complete
        /// general-purpose HL7 serialization library.
        /// </para>
        /// </remarks>
        private static string Escape(string value)
        {
            // -----------------------------------------------------
            // Validate Field Value
            // -----------------------------------------------------

            ArgumentNullException.ThrowIfNull(value);

            // -----------------------------------------------------
            // Replace Reserved HL7 Characters
            // -----------------------------------------------------

            // Replacement order is important.
            //
            // Escape the original backslash characters first.
            // Then replace the remaining reserved delimiters.
            //
            // HL7 escape sequences:
            //
            //     \E\ - Escape character
            //     \F\ - Field separator
            //     \S\ - Component separator
            //     \R\ - Repetition separator
            //     \T\ - Subcomponent separator

            return value
                .Replace("\\", "\\E\\")
                .Replace("|", "\\F\\")
                .Replace("^", "\\S\\")
                .Replace("~", "\\R\\")
                .Replace("&", "\\T\\");
        }
    }
}