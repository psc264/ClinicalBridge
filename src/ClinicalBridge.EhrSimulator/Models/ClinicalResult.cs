namespace ClinicalBridge.EhrSimulator.Models;

public sealed class ClinicalResult
{
    public required string ResultId { get; init; }

    public required string OrderId { get; init; }

    public required string PatientId { get; init; }

    public required string ProcedureCode { get; init; }

    public required string ProcedureName { get; init; }

    public required string CodingSystem { get; init; }

    public required string Value { get; init; }

    public required string Units { get; init; }

    public required string ReferenceRange { get; init; }

    public required DateTime ObservationDateTime { get; init; }

    public string ValueType { get; init; } = "NM";

    public string ResultStatus { get; init; } = "F";

    public string AbnormalFlag { get; init; } = "N";
}