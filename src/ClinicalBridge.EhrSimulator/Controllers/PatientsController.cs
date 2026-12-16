using ClinicalBridge.EhrSimulator.Models;
using ClinicalBridge.EhrSimulator.Services;
using Microsoft.AspNetCore.Mvc;

namespace ClinicalBridge.EhrSimulator.Controllers;

[ApiController]
[Route("api/patients")]
public sealed class PatientsController : ControllerBase
{
    private readonly PatientGenerator _generator;

    public PatientsController(PatientGenerator generator)
    {
        _generator = generator;
    }

    [HttpPost("generate")]
    [ProducesResponseType(typeof(Patient), StatusCodes.Status200OK)]
    public ActionResult<Patient> Generate()
    {
        Patient patient = _generator.Generate();

        return Ok(patient);
    }
}