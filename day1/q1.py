sentence=input("Enter a sentece:")

num_chars=len(sentence)

words=sentence.split()
num_words=len(words)

vowels="aeiouAEIOU"
num_vowels=0

for char in sentence:
    if char in vowels:
        num_vowels+=1
        
print("number of characters:",num_chars)
print("number of words:",num_words)
print("number of vowels:",num_vowels)