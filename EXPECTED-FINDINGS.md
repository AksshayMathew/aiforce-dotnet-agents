# Answer key for the OrderDesk sample (keep this out of AI Force)

## Summarization
- ASP.NET Core Web API on .NET 8, two projects: OrderDesk.Api -> OrderDesk.Core
- Layers: controller -> service -> repository -> SQL Server
- Endpoints: GET /api/orders?customer=, POST /api/orders, DELETE /api/orders/{id}

## Dependencies
- Swashbuckle.AspNetCore 6.5.0, Newtonsoft.Json 12.0.1 (Api)
- System.Data.SqlClient 4.8.0, System.Text.RegularExpressions 4.3.0 (Core)
- Newtonsoft.Json and System.Text.RegularExpressions are referenced but not used in code

## Vulnerabilities planted
- Old packages with published advisories: Newtonsoft.Json 12.0.1, System.Data.SqlClient 4.8.0, System.Text.RegularExpressions 4.3.0
- SQL injection in SqlOrderRepository.FindByCustomer
- Hard-coded password and API key in appsettings.json (both fake)
- No authentication or authorization on any endpoint
- CORS allows any origin
- Developer exception page enabled in every environment
- MD5 used in OrderService.ReceiptCode
