from app.application.use_cases.check_readiness import CheckReadiness


class StaticReadiness:
    def __init__(self, result: bool) -> None:
        self.result = result

    async def check(self) -> bool:
        return self.result


async def test_check_readiness_returns_port_result() -> None:
    assert await CheckReadiness(StaticReadiness(True)).execute() is True
    assert await CheckReadiness(StaticReadiness(False)).execute() is False
