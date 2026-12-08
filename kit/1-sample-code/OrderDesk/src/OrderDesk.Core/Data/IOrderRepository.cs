using OrderDesk.Core.Models;

namespace OrderDesk.Core.Data;

public interface IOrderRepository
{
    IReadOnlyList<Order> FindByCustomer(string customer);
    int Insert(Order order);
    void Delete(int id);
}
