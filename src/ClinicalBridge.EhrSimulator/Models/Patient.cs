namespace ClinicalBridge.EhrSimulator.Models
{
    public sealed class Patient
    {
        public required string PatientId { get; init; }
        public required string FirstName { get; init; }
        public required string LastName { get; init; }
        public required DateOnly DateOfBirth { get; init; }
        public required string Sex { get; init; }
        public string AssigningAuthority { get; init; } = "CLINICALBRIDGE";
    }
}

