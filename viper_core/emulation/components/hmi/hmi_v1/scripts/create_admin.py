from passlib.hash import bcrypt

password = "admin123"

print(bcrypt.hash(password))