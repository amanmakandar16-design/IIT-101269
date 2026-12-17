user_input=input("enter numbers separated by commas:")

items=user_input.split(",")

even_count=0
odd_count=0

for item in items:
    num=int(item.strip())
    if num%2==0:
        even_count+=1
    else:
        odd_count+=1

print("number of even numbers:",even_count)
print("number of odd numbers:",odd_count)