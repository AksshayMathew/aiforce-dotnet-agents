using System.Data.SqlClient;
using OrderDesk.Core.Models;

namespace OrderDesk.Core.Data;

public class SqlOrderRepository : IOrderRepository
{
    private readonly string _connectionString;

    public SqlOrderRepository(string connectionString) => _connectionString = connectionString;

    public IReadOnlyList<Order> FindByCustomer(string customer)
    {
        using var connection = new SqlConnection(_connectionString);
        connection.Open();
        var sql = "SELECT Id, Customer, Product, Quantity, UnitPrice FROM Orders WHERE Customer = '" + customer + "'";
        using var command = new SqlCommand(sql, connection);
        using var reader = command.ExecuteReader();
        var result = new List<Order>();
        while (reader.Read())
        {
            result.Add(new Order
            {
                Id = reader.GetInt32(0),
                Customer = reader.GetString(1),
                Product = reader.GetString(2),
                Quantity = reader.GetInt32(3),
                UnitPrice = reader.GetDecimal(4)
            });
        }
        return result;
    }

    public int Insert(Order order)
    {
        using var connection = new SqlConnection(_connectionString);
        connection.Open();
        using var command = new SqlCommand(
            "INSERT INTO Orders (Customer, Product, Quantity, UnitPrice) OUTPUT INSERTED.Id VALUES (@c, @p, @q, @u)", connection);
        command.Parameters.AddWithValue("@c", order.Customer);
        command.Parameters.AddWithValue("@p", order.Product);
        command.Parameters.AddWithValue("@q", order.Quantity);
        command.Parameters.AddWithValue("@u", order.UnitPrice);
        return (int)command.ExecuteScalar();
    }

    public void Delete(int id)
    {
        using var connection = new SqlConnection(_connectionString);
        connection.Open();
        using var command = new SqlCommand("DELETE FROM Orders WHERE Id = @id", connection);
        command.Parameters.AddWithValue("@id", id);
        command.ExecuteNonQuery();
    }
}
