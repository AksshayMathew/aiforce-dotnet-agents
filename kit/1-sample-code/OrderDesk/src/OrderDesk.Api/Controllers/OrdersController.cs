using Microsoft.AspNetCore.Mvc;
using OrderDesk.Core.Models;
using OrderDesk.Core.Services;

namespace OrderDesk.Api.Controllers;

[ApiController]
[Route("api/orders")]
public class OrdersController : ControllerBase
{
    private readonly OrderService _orders;

    public OrdersController(OrderService orders) => _orders = orders;

    [HttpGet]
    public IActionResult GetByCustomer([FromQuery] string customer) => Ok(_orders.FindByCustomer(customer));

    [HttpPost]
    public IActionResult Create([FromBody] Order order)
    {
        var id = _orders.Place(order);
        return Created($"/api/orders/{id}", new { id });
    }

    [HttpDelete("{id:int}")]
    public IActionResult Cancel(int id)
    {
        _orders.Cancel(id);
        return NoContent();
    }
}
