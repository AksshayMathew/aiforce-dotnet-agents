# How to identify the type of a .NET project

Use the project file (.csproj) first, then the code in Program.cs or Startup.cs.

## ASP.NET Core Web API
Project SDK is Microsoft.NET.Sdk.Web. Controllers carry the ApiController attribute and derive from ControllerBase,
or Program.cs declares minimal API routes with MapGet, MapPost, MapPut or MapDelete.
In a summary, list the endpoints and who they serve.

## ASP.NET Core MVC
SDK Microsoft.NET.Sdk.Web. Controllers derive from Controller and return views. There is a Views folder with .cshtml files.

## Razor Pages
SDK Microsoft.NET.Sdk.Web. A Pages folder with .cshtml files and matching PageModel classes. Program.cs calls MapRazorPages.

## Blazor
Files ending in .razor. Blazor WebAssembly uses SDK Microsoft.NET.Sdk.BlazorWebAssembly. Server-side Blazor uses the Web SDK.

## Worker service
SDK Microsoft.NET.Sdk.Worker, or classes deriving from BackgroundService. Runs background jobs without a web interface.

## Console application
OutputType is Exe and there is no web or worker setup.

## Class library
SDK Microsoft.NET.Sdk with no OutputType. Referenced by other projects. Usually holds domain models, services or data access.

## Test project
References xunit, NUnit or MSTest packages, or Microsoft.NET.Test.Sdk.

## Desktop application
UseWPF or UseWindowsForms is true in the project file.

## Azure Functions
References Microsoft.Azure.Functions.Worker or Microsoft.NET.Sdk.Functions. Methods carry a Function attribute.

## Target frameworks
net8.0 and later are modern .NET. netstandard2.0 is a library target usable by old and new applications.
net48 or net472 are legacy .NET Framework, which is Windows only. Mention legacy targets as a modernisation note.
