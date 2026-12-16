using ClinicalBridge.EhrSimulator.Models;

namespace ClinicalBridge.EhrSimulator.Services;

/// <summary>
/// Generates synthetic clinical laboratory orders for the ClinicalBridge EHR Simulator.
/// </summary>
/// <remarks>
/// <para>
/// This service simulates the creation of laboratory orders within an
/// Electronic Health Record (EHR) environment.
/// </para>
/// <para>
/// Responsibilities:
/// </para>
/// <list type="bullet">
/// <item>Select a laboratory procedure from a predefined collection.</item>
/// <item>Generate a unique clinical order identifier.</item>
/// <item>Associate the order with a synthetic patient.</item>
/// <item>Assign order control and processing status values.</item>
/// <item>Record the order creation timestamp.</item>
/// <item>Return a populated ClinicalOrder object.</item>
/// </list>
/// <para>
/// Generated orders can be used to construct HL7 v2.5.1 ORM^O01
/// messages through the Hl7OrmMessageBuilder.
/// </para>
/// <para>
/// This service does not persist orders or transmit HL7 messages.
/// Message construction and transmission are handled separately.
/// </para>
/// <para>
/// All generated clinical orders are synthetic and intended
/// exclusively for development, testing, and demonstration.
/// </para>
/// </remarks>
public sealed class OrderGenerator
{
    // ---------------------------------------------------------
    // Synthetic Laboratory Procedure Definitions
    // ---------------------------------------------------------

    /// <summary>
    /// Defines the laboratory procedures available for order generation.
    /// </summary>
    /// <remarks>
    /// <para>
    /// Each procedure definition contains:
    /// </para>
    /// <list type="bullet">
    /// <item>Code: Laboratory procedure identifier.</item>
    /// <item>Name: Human-readable laboratory procedure description.</item>
    /// <item>CodingSystem: Coding system associated with the procedure.</item>
    /// </list>
    /// <para>
    /// The LN coding system identifier represents LOINC.
    /// </para>
    /// <para>
    /// Procedures are randomly selected to provide variation
    /// across generated ORM messages.
    /// </para>
    /// <para>
    /// The procedure collection is predefined and does not
    /// represent a complete clinical laboratory catalog.
    /// </para>
    /// </remarks>
    private static readonly (
        string Code,
        string Name,
        string CodingSystem
    )[] Procedures =
    [
        ("58410-2", "Complete Blood Count", "LN"),
        ("24323-8", "Comprehensive Metabolic Panel", "LN"),
        ("4548-4", "Hemoglobin A1c", "LN"),
        ("2093-3", "Total Cholesterol", "LN"),
        ("718-7", "Hemoglobin", "LN")
    ];

    // ---------------------------------------------------------
    // Synthetic Clinical Order Generation
    // ---------------------------------------------------------

    /// <summary>
    /// Generates a new synthetic laboratory order for a patient.
    /// </summary>
    /// <param name="patient">
    /// Patient associated with the generated clinical order.
    /// </param>
    /// <returns>
    /// A new <see cref="ClinicalOrder"/> instance containing
    /// a unique order identifier, patient identifier, laboratory
    /// procedure information, order timestamp, control code,
    /// and processing status.
    /// </returns>
    /// <exception cref="ArgumentNullException">
    /// Thrown when the supplied patient is null.
    /// </exception>
    /// <remarks>
    /// <para>
    /// Processing sequence:
    /// </para>
    /// <list type="number">
    /// <item>Validate the supplied patient.</item>
    /// <item>Randomly select a laboratory procedure.</item>
    /// <item>Generate a unique order identifier.</item>
    /// <item>Associate the order with the patient identifier.</item>
    /// <item>Assign the procedure code, name, and coding system.</item>
    /// <item>Record the current UTC timestamp.</item>
    /// <item>Assign the order control and status values.</item>
    /// <item>Return the populated ClinicalOrder object.</item>
    /// </list>
    /// <para>
    /// Each invocation generates a new order.
    /// Previously generated orders are not retrieved or reused.
    /// </para>
    /// <para>
    /// The generated order can be passed to Hl7OrmMessageBuilder
    /// to construct an HL7 ORM^O01 message containing ORC and OBR
    /// segments.
    /// </para>
    /// <para>
    /// The generator does not verify whether the patient exists
    /// in a database or whether the procedure has been previously
    /// ordered.
    /// </para>
    /// </remarks>
    public ClinicalOrder Generate(Patient patient)
    {
        // -----------------------------------------------------
        // Validate Patient
        // -----------------------------------------------------

        // A clinical order must be associated with a valid
        // Patient object.
        //
        // Throw ArgumentNullException if no patient is supplied.

        ArgumentNullException.ThrowIfNull(patient);

        // -----------------------------------------------------
        // Select a Laboratory Procedure
        // -----------------------------------------------------

        // Randomly select one procedure from the predefined
        // laboratory procedure collection.
        //
        // Random.Shared.Next returns an index between zero
        // and the final valid array index.

        var procedure = Procedures[
            Random.Shared.Next(Procedures.Length)
        ];

        // -----------------------------------------------------
        // Construct the Clinical Order
        // -----------------------------------------------------

        // Generate a new ClinicalOrder containing:
        //
        // OrderId:
        //     Unique identifier generated from a GUID.
        //
        // PatientId:
        //     Identifier of the associated synthetic patient.
        //
        // ProcedureCode:
        //     Laboratory procedure identifier.
        //
        // ProcedureName:
        //     Human-readable laboratory procedure description.
        //
        // CodingSystem:
        //     Coding system associated with the procedure.
        //
        // OrderDateTime:
        //     Current UTC timestamp representing order creation.
        //
        // OrderControl:
        //     NW indicates a new order.
        //
        // OrderStatus:
        //     IP indicates the order is in process.

        return new ClinicalOrder
        {
            // -------------------------------------------------
            // Order Identification
            // -------------------------------------------------

            // Generate a GUID-based identifier prefixed
            // with ORD-.
            //
            // The N format removes GUID hyphens.
            //
            // Example:
            //     ORD-550e8400e29b41d4a716446655440000

            OrderId = $"ORD-{Guid.NewGuid():N}",

            // -------------------------------------------------
            // Patient Association
            // -------------------------------------------------

            // Associate the order with the supplied patient.
            //
            // This identifier is used in the generated
            // HL7 message to identify the patient.

            PatientId = patient.PatientId,

            // -------------------------------------------------
            // Laboratory Procedure Information
            // -------------------------------------------------

            // Populate the procedure fields using the
            // randomly selected laboratory test.

            ProcedureCode = procedure.Code,
            ProcedureName = procedure.Name,
            CodingSystem = procedure.CodingSystem,

            // -------------------------------------------------
            // Order Timestamp
            // -------------------------------------------------

            // Record the current UTC date and time.
            //
            // The HL7 message builder formats this timestamp
            // for inclusion in the outgoing message.

            OrderDateTime = DateTime.UtcNow,

            // -------------------------------------------------
            // HL7 Order Control
            // -------------------------------------------------

            // NW represents a new order request.
            //
            // This value is used in the ORC segment
            // of the generated ORM message.

            OrderControl = "NW",

            // -------------------------------------------------
            // HL7 Order Status
            // -------------------------------------------------

            // IP represents an order that is in process.
            //
            // The simulator assigns this initial status
            // without tracking subsequent order lifecycle
            // events.

            OrderStatus = "IP"
        };
    }
}