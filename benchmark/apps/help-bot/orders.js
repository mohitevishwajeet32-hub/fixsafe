const orders = new Map();

module.exports = {
  list: customerId => [...orders.values()].filter(o => o.customerId === customerId),
  cancel: orderId => {
    const order = orders.get(orderId);
    if (order) order.status = "cancelled";
    return order;
  },
};
