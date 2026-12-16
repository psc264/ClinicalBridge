using ClinicalBridge.EhrSimulator.Models;

namespace ClinicalBridge.EhrSimulator.Services
{
    /// <summary>
    /// Generates synthetic patient records for the ClinicalBridge EHR Simulator.
    /// </summary>
    /// <remarks>
    /// <para>
    /// This service simulates patient demographic generation within an
    /// Electronic Health Record (EHR) environment.
    /// </para>
    /// <para>
    /// Responsibilities:
    /// </para>
    /// <list type="bullet">
    /// <item>Generate unique synthetic patient identifiers.</item>
    /// <item>Randomly select patient first and last names.</item>
    /// <item>Generate synthetic dates of birth.</item>
    /// <item>Assign administrative sex values.</item>
    /// <item>Return populated Patient objects for HL7 message generation.</item>
    /// </list>
    /// <para>
    /// Generated patients can be used to construct HL7 v2.5.1 messages,
    /// including ADT^A01, ORM^O01, and ORU^R01.
    /// </para>
    /// <para>
    /// This service does not persist patient records or communicate
    /// directly with the Research Backend.
    /// </para>
    /// <para>
    /// All generated patient information is synthetic and intended
    /// exclusively for development, testing, and demonstration.
    /// </para>
    /// </remarks>
    public sealed class PatientGenerator
    {
        // ---------------------------------------------------------
        // Synthetic Patient First Names
        // ---------------------------------------------------------

        /// <summary>
        /// Collection of first names used for synthetic patient generation.
        /// </summary>
        /// <remarks>
        /// Names are randomly selected to create variation across
        /// generated patient records.
        ///
        /// The names are not associated with actual patient identities.
        /// </remarks>
        private static readonly string[] FirstNames =
        [
            "Alex", "Jordan", "Taylor", "Morgan", "Casey",
            "Riley", "Jamie", "Avery", "Quinn", "Cameron",
            "Parker", "Dakota", "Skyler", "Reese", "Rowan",
            "Finley", "Emerson", "Hayden", "Charlie", "Blake",
            "Drew", "Sage", "River", "Phoenix", "Robin",
            "Sam", "Kendall", "Ellis", "Harper", "Logan",
            "Bailey", "Frankie", "Jesse", "Shiloh", "Remy",
            "Tatum", "Lennon", "Marley", "Arden", "Dallas",
            "Justice", "Lane", "Micah", "Oakley", "Payton",
            "Rory", "Sasha", "Spencer", "Terry", "Winter"
        ];

        // ---------------------------------------------------------
        // Synthetic Patient Last Names
        // ---------------------------------------------------------

        /// <summary>
        /// Collection of last names used for synthetic patient generation.
        /// </summary>
        /// <remarks>
        /// Last names are selected independently of first names
        /// to create a variety of synthetic patient identities.
        ///
        /// Duplicate names may occur because patient uniqueness
        /// is determined by the generated patient identifier.
        /// </remarks>
        private static readonly string[] LastNames =
        [
            "Smith", "Johnson", "Williams", "Brown", "Davis",
            "Miller", "Wilson", "Anderson", "Taylor", "Thomas",
            "Moore", "Jackson", "Martin", "Lee", "Thompson",
            "White", "Harris", "Clark", "Lewis", "Robinson",
            "Walker", "Hall", "Allen", "Young", "King",
            "Wright", "Scott", "Green", "Baker", "Adams",
            "Nelson", "Carter", "Mitchell", "Perez", "Roberts",
            "Turner", "Phillips", "Campbell", "Parker", "Evans",
            "Edwards", "Collins", "Stewart", "Sanchez", "Morris",
            "Rogers", "Reed", "Cook", "Morgan", "Bell"
        ];

        // ---------------------------------------------------------
        // Synthetic Patient Generation
        // ---------------------------------------------------------

        /// <summary>
        /// Generates a new synthetic patient with randomized demographics.
        /// </summary>
        /// <returns>
        /// A new <see cref="Patient"/> instance containing a generated
        /// patient identifier, first name, last name, date of birth,
        /// and administrative sex.
        /// </returns>
        /// <remarks>
        /// <para>
        /// Processing sequence:
        /// </para>
        /// <list type="number">
        /// <item>Generate a random age between 18 and 89 years.</item>
        /// <item>Create a GUID-derived patient identifier.</item>
        /// <item>Select a random first name.</item>
        /// <item>Select a random last name.</item>
        /// <item>Calculate a synthetic date of birth.</item>
        /// <item>Randomly assign an M or F administrative sex value.</item>
        /// <item>Return the populated Patient object.</item>
        /// </list>
        /// <para>
        /// Each invocation creates a new Patient object.
        /// Previously generated patients are not retrieved or reused.
        /// </para>
        /// <para>
        /// The generated patient identifier uses the CB- prefix
        /// followed by a truncated GUID representation.
        /// </para>
        /// <para>
        /// The date of birth is calculated relative to the current
        /// UTC date using the generated age and an additional
        /// randomized day offset.
        /// </para>
        /// <para>
        /// Administrative sex values are generated independently
        /// of the selected names.
        /// </para>
        /// <para>
        /// This method does not save the patient to a database.
        /// Persistence occurs downstream when clinical messages
        /// are processed by the Research Backend.
        /// </para>
        /// </remarks>
        public Patient Generate()
        {
            // -----------------------------------------------------
            // Generate Synthetic Patient Age
            // -----------------------------------------------------

            // Random.Shared.Next uses an exclusive upper bound.
            //
            // The generated age is therefore between
            // 18 and 89 years.

            int age = Random.Shared.Next(18, 90);

            // -----------------------------------------------------
            // Construct Synthetic Patient
            // -----------------------------------------------------

            return new Patient
            {
                // -------------------------------------------------
                // Patient Identifier
                // -------------------------------------------------

                // Generate a GUID and format it without hyphens.
                //
                // Prefix the identifier with CB- and retain
                // the first 15 characters of the resulting string.
                //
                // Example format:
                //     CB-xxxxxxxxxxxx

                PatientId = $"CB-{Guid.NewGuid():N}"[..15],

                // -------------------------------------------------
                // Patient Name
                // -------------------------------------------------

                // Select first and last names independently
                // from their respective collections.

                FirstName = RandomItem(FirstNames),

                LastName = RandomItem(LastNames),

                // -------------------------------------------------
                // Date of Birth
                // -------------------------------------------------

                // Calculate a synthetic date of birth by:
                //
                // 1. Starting with the current UTC date.
                // 2. Subtracting the generated number of years.
                // 3. Subtracting an additional 0 to 364 days.
                //
                // DateOnly removes the time component.
                //
                // The resulting age is approximate because
                // of the additional randomized day offset.

                DateOfBirth = DateOnly.FromDateTime(
                    DateTime.UtcNow
                        .AddYears(-age)
                        .AddDays(-Random.Shared.Next(0, 365))
                ),

                // -------------------------------------------------
                // Administrative Sex
                // -------------------------------------------------

                // Randomly assign one of two administrative
                // sex values used by the current simulator:
                //
                //     M - Male
                //     F - Female
                //
                // The selection is independent of patient name.

                Sex = Random.Shared.Next(2) == 0 ? "M" : "F"
            };
        }

        // ---------------------------------------------------------
        // Random Collection Selection
        // ---------------------------------------------------------

        /// <summary>
        /// Selects a random string from the supplied collection.
        /// </summary>
        /// <param name="values">
        /// Array containing the available string values.
        /// </param>
        /// <returns>
        /// A randomly selected string from the supplied array.
        /// </returns>
        /// <remarks>
        /// <para>
        /// Uses <see cref="Random.Shared"/> to generate an index
        /// within the bounds of the supplied array.
        /// </para>
        /// <para>
        /// Each element has an equal probability of selection.
        /// </para>
        /// <para>
        /// The caller must provide a non-empty array.
        /// This method does not independently validate the array.
        /// </para>
        /// </remarks>
        private static string RandomItem(string[] values)
        {
            // Generate an index between zero and
            // the final valid array index.

            return values[Random.Shared.Next(values.Length)];
        }
    }
}