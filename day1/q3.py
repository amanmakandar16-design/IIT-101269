import csv

filename = "Products.csv"

products = []
with open(filename, mode="r", newline="", encoding="utf-8") as file:
    reader = csv.DictReader(file)
    for row in reader:
        products.append(row)

print("--- Product List ---")
for p in products:
    print(f"Name: {p['ProductName']} | Category: {p['Category']} | Price: ₹{p['Price']} | Quantity: {p['Quantity']}")

total_rows = len(products)
print("\nTotal number of rows:", total_rows)

above_500 = 0
total_price = 0.0
total_quantity = 0

for p in products:
    price = float(p["Price"])
    qty = int(p["Quantity"])

    if price > 500:
        above_500 += 1

    total_price += price
    total_quantity += qty

print("Total products priced above 500:", above_500)

average_price = total_price / total_rows if total_rows > 0 else 0
print(f"Average price of all products: ₹{average_price:.2f}")

target_category = input("\nEnter a category to filter: ").strip().lower()
print(f"--- Products in '{target_category}' ---")

found = False
for p in products:
    if p["Category"].strip().lower() == target_category:
        print(f"- {p['ProductName']} (₹{p['Price']}, Qty: {p['Quantity']})")
        found = True

if not found:
    print("No products found in that category.")

print("\nTotal quantity of all items in stock:", total_quantity)