using ClinicalBridge.EhrSimulator.Configuration;
using ClinicalBridge.EhrSimulator.Services;

var builder = WebApplication.CreateBuilder(args);

// Registered app services
builder.Services.AddControllers();
builder.Services.AddOpenApi();

builder.Services.AddSingleton<PatientGenerator>();
builder.Services.AddSingleton<Hl7AdtMessageBuilder>();
builder.Services.AddSingleton<OrderGenerator>();
builder.Services.AddSingleton<Hl7OrmMessageBuilder>();
builder.Services.AddSingleton<ResultGenerator>();
builder.Services.AddSingleton<Hl7OruMessageBuilder>();

builder.Services.AddSingleton<MllpClient>();
builder.Services
    .AddOptions<MllpOptions>()
    .Bind(builder.Configuration.GetSection(MllpOptions.SectionName))
    .ValidateDataAnnotations()
    .ValidateOnStart();
builder.Services.AddCors(options =>
{
    options.AddPolicy("ClinicalBridgeWeb", policy =>
    {
        policy
            .WithOrigins(
                "http://localhost:5173",
                "http://127.0.0.1:5173",
                "http://localhost:8085",
                "http://127.0.0.1:8085"
            )
            .WithMethods("POST")
            .WithHeaders("Content-Type");
    });
});


var app = builder.Build();

// Configure the HTTP request pipeline.
if (app.Environment.IsDevelopment())
{
    app.MapOpenApi();
}

app.UseHttpsRedirection();

app.UseCors("ClinicalBridgeWeb");
app.UseAuthorization();

app.MapControllers();

app.Run();
