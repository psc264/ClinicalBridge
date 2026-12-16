using ClinicalBridge.EhrSimulator.Services;
using Microsoft.AspNetCore.Mvc;

namespace ClinicalBridge.EhrSimulator.Controllers
{
    [ApiController]
    [Route("api/hl7")]
    public sealed class Hl7Controller : ControllerBase
    {
        private readonly PatientGenerator _patientGenerator;
        private readonly Hl7AdtMessageBuilder _adtBuilder;
        private readonly OrderGenerator _orderGenerator;
        private readonly Hl7OrmMessageBuilder _ormBuilder;
        private readonly ResultGenerator _resultGenerator;
        private readonly Hl7OruMessageBuilder _oruBuilder;

        private readonly MllpClient _mllpClient;

        public Hl7Controller(
            PatientGenerator patientGenerator,
            Hl7AdtMessageBuilder adtBuilder,
            OrderGenerator orderGenerator,
            Hl7OrmMessageBuilder ormBuilder,
            ResultGenerator resultGenerator,
            Hl7OruMessageBuilder oruBuilder,
            MllpClient mllpClient)
        {
            _patientGenerator = patientGenerator;
            _adtBuilder = adtBuilder;
            _orderGenerator = orderGenerator;
            _ormBuilder = ormBuilder;
            _resultGenerator = resultGenerator;
            _oruBuilder = oruBuilder;
            _mllpClient = mllpClient;
        }

        [HttpPost("adt/a01/generate")]
        [Produces("text/plain")]
        public ContentResult GenerateAdmission()
        {
            var patient = _patientGenerator.Generate();

            string hl7Message = _adtBuilder.BuildAdmission(patient);

            return Content(
                hl7Message,
                "text/plain"
            );
        }

        [HttpPost("adt/a01/send")]
        public async Task<IActionResult> SendAdmission(CancellationToken cancellationToken)
        {
            var patient = _patientGenerator.Generate();
            string hl7Message = _adtBuilder.BuildAdmission(patient);

            try
            {
                string acknowledgment = await _mllpClient.SendAsync(hl7Message, cancellationToken);

                return Ok(new
                {
                    Patient = patient,
                    Message = hl7Message,
                    Acknowledgment = acknowledgment
                });
            }
            catch (OperationCanceledException) when (cancellationToken.IsCancellationRequested)
            {
                throw;
            }
            catch (Exception ex) when (
                ex is IOException ||
                ex is System.Net.Sockets.SocketException ||
                ex is OperationCanceledException)
            {
                return StatusCode(503, new
                {
                    Error = "MLLP middleware unavailable or timed out."
                });
            }
        }


        [HttpPost("orm/o01/generate")]
        [Produces("text/plain")]
        public ContentResult GenerateOrder()
        {
            var patient = _patientGenerator.Generate();

            var order = _orderGenerator.Generate(patient);

            string hl7Message = _ormBuilder.BuildOrder(
                patient,
                order
            );

            return Content(
                hl7Message,
                "text/plain"
            );
        }

        [HttpPost("orm/o01/send")]
        public async Task<IActionResult> SendOrder(CancellationToken cancellationToken)
        {
            var patient = _patientGenerator.Generate();

            var order = _orderGenerator.Generate(patient);

            string hl7Message = _ormBuilder.BuildOrder(
                patient,
                order
            );

            try
            {
                string acknowledgment = await _mllpClient.SendAsync(
                    hl7Message,
                    cancellationToken
                );

                return Ok(new
                {
                    Patient = patient,
                    Order = order,
                    Message = hl7Message,
                    Acknowledgment = acknowledgment
                });
            }
            catch (OperationCanceledException)
                when (cancellationToken.IsCancellationRequested)
            {
                throw;
            }
            catch (Exception ex) when (
                ex is IOException ||
                ex is System.Net.Sockets.SocketException ||
                ex is OperationCanceledException)
            {
                return StatusCode(503, new
                {
                    Error = "MLLP middleware unavailable or timed out."
                });
            }
        }

        [HttpPost("oru/r01/generate")]
        [Produces("text/plain")]
        public ContentResult GenerateResult()
        {
            var patient = _patientGenerator.Generate();

            var result = _resultGenerator.Generate(patient);

            string hl7Message = _oruBuilder.BuildResult(
                patient,
                result
            );

            return Content(
                hl7Message,
                "text/plain"
            );
        }

        [HttpPost("oru/r01/send")]
        public async Task<IActionResult> SendResult(
            CancellationToken cancellationToken)
        {
            var patient = _patientGenerator.Generate();

            var result = _resultGenerator.Generate(patient);

            string hl7Message = _oruBuilder.BuildResult(
                patient,
                result
            );

            try
            {
                string acknowledgment = await _mllpClient.SendAsync(
                    hl7Message,
                    cancellationToken
                );

                return Ok(new
                {
                    Patient = patient,
                    Result = result,
                    Message = hl7Message,
                    Acknowledgment = acknowledgment
                });
            }
            catch (OperationCanceledException)
                when (cancellationToken.IsCancellationRequested)
            {
                throw;
            }
            catch (Exception ex) when (
                ex is IOException ||
                ex is System.Net.Sockets.SocketException ||
                ex is OperationCanceledException)
            {
                return StatusCode(503, new
                {
                    Error = "MLLP middleware unavailable or timed out."
                });
            }
        }

    }
}