from examples.user_manager_app.domain.ports.output_ports.user_repository import UserRepository


class MockUserRepository(UserRepository):
    def save(self, user_data: dict) -> str:
        return f"user_{hash(str(user_data)) % 1000}"
