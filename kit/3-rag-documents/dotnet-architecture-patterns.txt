# Recognising architecture patterns in .NET code

Name a pattern only when the code shows its signals. If the signals are weak, say "resembles".

## Layered (N-tier) architecture
Signals: controllers call services, services call repositories, repositories talk to the database.
Often split into projects or folders named Api, Core, Business, Data or Infrastructure.
Describe it as a request path, for example: controller to service to repository to database.

## Clean or Onion architecture
Signals: projects named Domain, Application, Infrastructure and Presentation or Web.
The Domain project references no other project. Dependencies point inward.

## Repository pattern
Signals: an interface such as IOrderRepository and a class implementing it that contains the data access.

## Dependency injection
Signals: builder.Services.AddScoped, AddTransient or AddSingleton, and constructor parameters typed as interfaces.
Lifetimes: Singleton lives for the whole application, Scoped for one web request, Transient is new on every use.

## CQRS with MediatR
Signals: classes implementing IRequest and IRequestHandler, folders named Commands and Queries.

## Data access styles
Entity Framework Core: a class deriving from DbContext with DbSet properties.
Dapper: calls such as QueryAsync on a database connection.
ADO.NET: SqlConnection, SqlCommand and a data reader used directly.

## Microservices
Signals: several independently runnable web or worker projects communicating over HTTP, gRPC or a message broker.
One web project with libraries is not a microservice system; call it a modular or layered application.

## Cross-cutting concerns worth mentioning
Middleware order in Program.cs, authentication and authorization setup, logging, configuration in appsettings.json,
exception handling, CORS and API documentation with Swagger.
