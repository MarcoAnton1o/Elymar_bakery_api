from argon2 import PasswordHasher
from argon2 import exceptions as argon2_exc

ph = PasswordHasher(
    time_cost=3,
    parallelism=2,
    hash_len=32,
    salt_len=16,
)


def hash_password(plain_password: str) -> str:
    return ph.hash(plain_password)


def verify_password(plain_password: str, hashed: str) -> tuple[bool, str | None]:

    try:
        ph.verify(hashed, plain_password)
        if ph.check_needs_rehash(hashed):
            return True, ph.hash(plain_password)

        return True, None
    except argon2_exc.VerifyMismatchError:
        return False, None
    except argon2_exc.VerificationError:
        return False, None
