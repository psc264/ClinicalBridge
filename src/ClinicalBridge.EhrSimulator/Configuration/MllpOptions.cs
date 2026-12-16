using System.ComponentModel.DataAnnotations;

namespace ClinicalBridge.EhrSimulator.Configuration
{
    public sealed class MllpOptions
    {
        public const string SectionName = "Mllp";
        [Required]
        public string Host { get; set; } = "127.0.0.1";
        [Range(1, 65535)]
        public int Port { get; set; } = 2575;
        [Range(1, 300)]
        public int TimeoutSeconds { get; set; } = 10;
    }
}

