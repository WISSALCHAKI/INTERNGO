from backend.auth import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token
)

# 1. Tester le hachage
password = "Test123456"
hashed = hash_password(password)

print("Mot de passe haché :", hashed)

# 2. Tester la vérification
print("Mot de passe correct :", verify_password(password, hashed))
print("Mot de passe incorrect :", verify_password("Erreur123", hashed))

# 3. Tester JWT
token = create_access_token("USER_001")
print("Token généré :", token)

# 4. Décoder JWT
user_id = decode_access_token(token)
print("Utilisateur identifié :", user_id)