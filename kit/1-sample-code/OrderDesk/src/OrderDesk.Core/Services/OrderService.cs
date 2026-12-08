using System.Security.Cryptography;
using System.Text;
using OrderDesk.Core.Data;
using OrderDesk.Core.Models;

namespace OrderDesk.Core.Services;

public class OrderService
{
    private readonly IOrderRepository _repository;

    public OrderService(IOrderRepository repository) => _repository = repository;

    public IReadOnlyList<Order> FindByCustomer(string customer) => _repository.FindByCustomer(customer);

    public int Place(Order order)
    {
        if (order.Quantity <= 0) throw new ArgumentException("Quantity must be positive.");
        return _repository.Insert(order);
    }

    public void Cancel(int id) => _repository.Delete(id);

    public static string ReceiptCode(Order order)
    {
        var bytes = MD5.HashData(Encoding.UTF8.GetBytes($"{order.Id}:{order.Customer}"));
        return Convert.ToHexString(bytes);
    }
}
