using ClinicalBridge.EhrSimulator.Models;

namespace ClinicalBridge.EhrSimulator.Services;

/// <summary>
/// Generates synthetic laboratory results for the ClinicalBridge EHR Simulator.
/// </summary>
/// <remarks>
/// <para>
/// This service simulates laboratory observation data that can be incorporated
/// into HL7 v2.5.1 ORU^R01 messages.
/// </para>
/// <para>
/// Responsibilities:
/// </para>
/// <list type="bullet">
/// <item>Select a laboratory test from a predefined collection.</item>
/// <item>Generate a synthetic numeric observation value.</item>
/// <item>Determine whether the value is within the configured reference range.</item>
/// <item>Assign an HL7 abnormal-result flag.</item>
/// <item>Associate the result with a synthetic patient and order identifier.</item>
/// <item>Return a populated ClinicalResult object.</item>
/// </list>
/// <para>
/// The generated result is passed to Hl7OruMessageBuilder for HL7 message
/// construction. Transmission is handled separately by the MLLP client.
/// </para>
/// <para>
/// All laboratory values and reference ranges are intended for demonstration
/// purposes only and must not be used for clinical decision-making.
/// </para>
/// </remarks>
public sealed class ResultGenerator
{
    // ---------------------------------------------------------
    // Synthetic Laboratory Test Definitions
    // ---------------------------------------------------------

    /// <summary>
    /// Defines the laboratory tests available for synthetic result generation.
    /// </summary>
    /// <remarks>
    /// Each test definition contains:
    /// <list type="bullet">
    /// <item>Code: Laboratory observation identifier.</item>
    /// <item>Name: Human-readable laboratory test description.</item>
    /// <item>Units: Measurement units for the observation.</item>
    /// <item>ReferenceRange: Demonstration reference interval.</item>
    /// <item>Minimum: Lowest possible generated value.</item>
    /// <item>Maximum: Highest possible generated value.</item>
    /// </list>
    ///
    /// The codes use the LN coding system identifier for LOINC.
    ///
    /// Generation limits intentionally extend beyond some reference
    /// intervals to produce normal, high, and low observations.
    ///
    /// These reference intervals are simplified demonstration values
    /// and are not intended to represent patient-specific clinical ranges.
    /// </remarks>
    private static readonly (
        string Code,
        string Name,
        string Units,
        string ReferenceRange,
        double Minimum,
        double Maximum
    )[] Tests =
    [
        ("718-7", "Hemoglobin", "g/dL", "12.0-17.5", 10.0, 19.0),
        ("4548-4", "Hemoglobin A1c", "%", "4.0-5.6", 4.0, 9.0),
        ("2093-3", "Total Cholesterol", "mg/dL", "0-199", 120.0, 280.0),
        ("2345-7", "Glucose", "mg/dL", "70-99", 65.0, 180.0)
    ];

    // ---------------------------------------------------------
    // Synthetic Laboratory Result Generation
    // ---------------------------------------------------------

    /// <summary>
    /// Generates a synthetic laboratory result for the specified patient.
    /// </summary>
    /// <param name="patient">
    /// Patient associated with the generated laboratory observation.
    /// </param>
    /// <returns>
    /// A ClinicalResult containing the selected laboratory test,
    /// generated observation value, units, reference range,
    /// abnormal-result flag, and identifying information.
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
    /// <item>Randomly select a laboratory test.</item>
    /// <item>Generate a numeric result within the test's generation limits.</item>
    /// <item>Parse the configured reference interval.</item>
    /// <item>Determine the abnormal-result indicator.</item>
    /// <item>Format the observation value using invariant culture.</item>
    /// <item>Create and return a ClinicalResult.</item>
    /// </list>
    /// <para>
    /// A new order identifier is generated for each result.
    /// The generator does not retrieve or validate an existing ORM order.
    /// </para>
    /// <para>
    /// The generated result is not persisted or transmitted by this method.
    /// </para>
    /// </remarks>
    public ClinicalResult Generate(Patient patient)
    {
        // -----------------------------------------------------
        // Validate Patient
        // -----------------------------------------------------

        // A laboratory result must be associated with a
        // valid Patient object.

        ArgumentNullException.ThrowIfNull(patient);

        // -----------------------------------------------------
        // Select a Synthetic Laboratory Test
        // -----------------------------------------------------

        // Randomly select one test from the predefined
        // laboratory test collection.

        var test = Tests[
            Random.Shared.Next(Tests.Length)
        ];

        // -----------------------------------------------------
        // Generate the Observation Value
        // -----------------------------------------------------

        // Generate a floating-point value between the
        // configured minimum and maximum generation limits.
        //
        // Random.Shared.NextDouble() returns a value
        // greater than or equal to 0 and less than 1.

        double value = test.Minimum +
            Random.Shared.NextDouble() *
            (test.Maximum - test.Minimum);

        // -----------------------------------------------------
        // Parse the Reference Range
        // -----------------------------------------------------

        // Reference ranges are stored as strings using
        // the format:
        //
        //     lowerLimit-upperLimit
        //
        // Example:
        //     "12.0-17.5"
        //
        // Split the string to obtain the numeric boundaries.

        string[] rangeParts = test.ReferenceRange.Split('-');

        // Parse the lower reference boundary.
        //
        // InvariantCulture ensures consistent decimal
        // interpretation regardless of system locale.

        double lowerLimit = double.Parse(
            rangeParts[0],
            System.Globalization.CultureInfo.InvariantCulture
        );

        // Parse the upper reference boundary.

        double upperLimit = double.Parse(
            rangeParts[1],
            System.Globalization.CultureInfo.InvariantCulture
        );

        // -----------------------------------------------------
        // Determine the HL7 Abnormal-Result Flag
        // -----------------------------------------------------

        // Compare the generated value with the configured
        // demonstration reference interval.
        //
        // HL7 abnormal-result indicators:
        //
        //     L - Below the reference range
        //     H - Above the reference range
        //     N - Within the reference range
        //
        // These comparisons are simplified and do not
        // account for patient-specific clinical factors.

        string abnormalFlag =
            value < lowerLimit ? "L" :
            value > upperLimit ? "H" :
            "N";

        // -----------------------------------------------------
        // Format the Observation Value
        // -----------------------------------------------------

        // Format the numeric result with one decimal place.
        //
        // InvariantCulture ensures that the decimal separator
        // remains consistent when generating HL7 content.
        //
        // Example:
        //     13.456 -> "13.5"

        string resultValue = value.ToString(
            "F1",
            System.Globalization.CultureInfo.InvariantCulture
        );

        // -----------------------------------------------------
        // Construct the Clinical Result
        // -----------------------------------------------------

        // Generate unique identifiers for the result
        // and its associated synthetic order.
        //
        // ResultId:
        //     Identifies this generated laboratory result.
        //
        // OrderId:
        //     Represents a synthetic order identifier.
        //     It is not linked to a previously stored ORM.
        //
        // PatientId:
        //     Preserves the identifier of the supplied patient.
        //
        // ObservationDateTime:
        //     Records the current UTC timestamp.
        //
        // ValueType:
        //     NM indicates a numeric HL7 observation.
        //
        // ResultStatus:
        //     F indicates a final result.
        //
        // AbnormalFlag:
        //     Contains the calculated H, L, or N indicator.

        return new ClinicalResult
        {
            ResultId = $"RES-{Guid.NewGuid():N}",
            OrderId = $"ORD-{Guid.NewGuid():N}",
            PatientId = patient.PatientId,
            ProcedureCode = test.Code,
            ProcedureName = test.Name,
            CodingSystem = "LN",
            Value = resultValue,
            Units = test.Units,
            ReferenceRange = test.ReferenceRange,
            ObservationDateTime = DateTime.UtcNow,
            ValueType = "NM",
            ResultStatus = "F",
            AbnormalFlag = abnormalFlag
        };
    }
}