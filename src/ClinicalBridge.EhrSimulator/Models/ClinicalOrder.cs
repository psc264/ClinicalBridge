namespace ClinicalBridge.EhrSimulator.Models;

public sealed class ClinicalOrder
{
    public required string OrderId { get; init; }
    public required string PatientId { get; init; }
    public required string ProcedureCode { get; init; }
    public required string ProcedureName { get; init; }
    public required string CodingSystem { get; init; }
    public required DateTime OrderDateTime { get; init; }
    public string OrderControl { get; init; } = "NW";
    public string OrderStatus { get; init; } = "IP";
}