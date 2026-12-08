"""Comprehensive tests for all Result methods."""

import inspect

import pytest

from neverthrow import result
from neverthrow.result import (
    Err,
    Ok,
    Result,
    flat_wrap,
    flat_wrap_async,
    is_err,
    is_ok,
    wrap,
    wrap_async,
)


class TestMap:
    """Tests for the map method."""

    def test_map_on_ok_transforms_value(self) -> None:
        """Map on Ok applies the function to the value."""
        r: Result[int, str] = Ok(5)
        mapped = r.map(lambda x: x * 2)

        assert is_ok(mapped)
        assert mapped.value == 10

    def test_map_on_ok_with_type_change(self) -> None:
        """Map on Ok can change the value type."""
        r: Result[int, str] = Ok(42)
        mapped = r.map(str)

        assert is_ok(mapped)
        assert mapped.value == "42"

    def test_map_on_err_does_not_apply_function(self) -> None:
        """Map on Err does not apply the function."""
        r: Result[int, str] = Err("error")
        mapped = r.map(lambda x: f"x is {x}")

        assert is_err(mapped)
        assert mapped.error == "error"

    def test_map_chains_multiple_transformations(self) -> None:
        """Multiple map calls chain together."""
        r: Result[int, str] = Ok(5)
        result = r.map(lambda x: x * 2).map(lambda x: x + 3).map(str)

        assert is_ok(result)
        assert result.value == "13"  # (5 * 2 + 3) = "13"


class TestMapErr:
    """Tests for the map_err method."""

    def test_map_err_on_err_transforms_error(self) -> None:
        """map_err on Err applies the function to the error."""
        r: Result[int, str] = Err("error")
        mapped = r.map_err(lambda e: e.upper())

        assert is_err(mapped)
        assert mapped.error == "ERROR"

    def test_map_err_on_err_with_type_change(self) -> None:
        """map_err on Err can change the error type."""
        r: Result[int, str] = Err("error")
        mapped = r.map_err(len)

        assert is_err(mapped)
        assert mapped.error == 5

    def test_map_err_on_ok_does_not_apply_function(self) -> None:
        """map_err on Ok does not apply the function."""
        r: Result[int, str] = Ok(42)
        mapped = r.map_err(lambda e: str(e).upper())

        assert is_ok(mapped)
        assert mapped.value == 42

    def test_map_err_chains_multiple_transformations(self) -> None:
        """Multiple map_err calls chain together."""
        r: Result[int, str] = Err("error")
        result = r.map_err(lambda e: e.upper()).map_err(lambda e: f"[{e}]")

        assert is_err(result)
        assert result.error == "[ERROR]"


class TestOrElse:
    """Tests for the or_else method."""

    def test_or_else_on_err_recovers_with_ok(self) -> None:
        """or_else on Err can recover with an Ok."""
        r: Result[int, str] = Err("error")
        result = r.or_else(lambda _: Ok(42))

        assert is_ok(result)
        assert result.value == 42

    def test_or_else_on_err_can_return_another_err(self) -> None:
        """or_else on Err can return a different Err."""
        r: Result[int, str] = Err("first error")
        result = r.or_else(lambda e: Err(f"handled: {e}"))

        assert is_err(result)
        assert result.error == "handled: first error"

    def test_or_else_on_ok_does_not_apply_function(self) -> None:
        """or_else on Ok does not apply the function."""
        r: Result[int, str] = Ok(42)
        result = r.or_else(lambda _: Ok(0))

        assert is_ok(result)
        assert result.value == 42

    def test_or_else_chains_multiple_recovery_attempts(self) -> None:
        """Multiple or_else calls can chain recovery logic."""
        r: Result[int, str] = Err("error")
        result = (
            r.or_else(lambda _: Err("still failing"))
            .or_else(lambda _: Err("still failing 2"))
            .or_else(lambda _: Ok(100))
        )

        assert is_ok(result)
        assert result.value == 100


class TestUnwrapOr:
    """Tests for the unwrap_or method."""

    def test_unwrap_or_on_ok_returns_value(self) -> None:
        """unwrap_or on Ok returns the Ok value."""
        r: Result[int, str] = Ok(42)
        value = r.unwrap_or(0)

        assert value == 42

    def test_unwrap_or_on_err_returns_default(self) -> None:
        """unwrap_or on Err returns the default value."""
        r: Result[int, str] = Err("error")
        value = r.unwrap_or(0)

        assert value == 0

    def test_unwrap_or_with_different_types(self) -> None:
        """unwrap_or works with different default types."""
        r: Result[str, str] = Err("error")
        value = r.unwrap_or("default")

        assert value == "default"


class TestUnwrapOrElse:
    """Tests for the unwrap_or_else method."""

    def test_unwrap_or_else_on_ok_returns_value(self) -> None:
        """unwrap_or_else on Ok returns the Ok value."""
        r: Result[int, str] = Ok(42)
        value = r.unwrap_or_else(lambda _: 0)

        assert value == 42

    def test_unwrap_or_else_on_err_calls_function(self) -> None:
        """unwrap_or_else on Err calls the function with the error."""
        r: Result[int, str] = Err("error")
        value = r.unwrap_or_else(len)

        assert value == 5

    def test_unwrap_or_else_on_err_computes_default(self) -> None:
        """unwrap_or_else on Err can compute a default based on the error."""
        r: Result[int, str] = Err("custom error")
        value = r.unwrap_or_else(lambda e: 0 if "custom" in e else -1)

        assert value == 0


class TestInspect:
    """Tests for the inspect method."""

    def test_inspect_on_ok_calls_function(self) -> None:
        """Inspect on Ok calls the function with the value."""
        side_effects: list[int] = []
        r: Result[int, str] = Ok(42)
        result = r.inspect(side_effects.append)

        assert is_ok(result)
        assert result.value == 42
        assert side_effects == [42]

    def test_inspect_on_err_does_not_call_function(self) -> None:
        """Inspect on Err does not call the function."""
        side_effects: list[int] = []
        r: Result[int, str] = Err("error")
        result = r.inspect(side_effects.append)

        assert is_err(result)
        assert result.error == "error"
        assert side_effects == []

    def test_inspect_chains_with_other_operations(self) -> None:
        """Inspect can be chained with other operations."""
        side_effects: list[str] = []
        r: Result[int, str] = Ok(5)
        result = (
            r.map(lambda x: x * 2)
            .inspect(lambda x: side_effects.append(f"after map: {x}"))
            .map(lambda x: x + 3)
        )

        assert is_ok(result)
        assert result.value == 13
        assert side_effects == ["after map: 10"]


class TestInspectErr:
    """Tests for the inspect_err method."""

    def test_inspect_err_on_err_calls_function(self) -> None:
        """inspect_err on Err calls the function with the error."""
        side_effects: list[str] = []
        r: Result[int, str] = Err("error")
        result = r.inspect_err(side_effects.append)

        assert is_err(result)
        assert result.error == "error"
        assert side_effects == ["error"]

    def test_inspect_err_on_ok_does_not_call_function(self) -> None:
        """inspect_err on Ok does not call the function."""
        side_effects: list[str] = []
        r: Result[int, str] = Ok(42)
        result = r.inspect_err(side_effects.append)

        assert is_ok(result)
        assert result.value == 42
        assert side_effects == []

    def test_inspect_err_chains_with_other_operations(self) -> None:
        """inspect_err can be chained with other operations."""
        side_effects: list[str] = []
        r: Result[int, str] = Err("error")
        result = (
            r.map_err(lambda e: e.upper())
            .inspect_err(lambda e: side_effects.append(f"after map_err: {e}"))
            .or_else(lambda _: Err("recovered"))
        )

        assert is_err(result)
        assert result.error == "recovered"
        assert side_effects == ["after map_err: ERROR"]


class TestFlatten:
    """Tests for the flatten method."""

    def test_flatten_ok_ok_returns_inner_ok(self) -> None:
        """Flatten on Ok(Ok(x)) returns Ok(x)."""
        r: Result[Result[int, str], str] = Ok(Ok(42))
        result = r.flatten()

        assert is_ok(result)
        assert result.value == 42

    def test_flatten_ok_err_returns_inner_err(self) -> None:
        """Flatten on Ok(Err(e)) returns Err(e)."""
        r: Result[Result[int, str], str] = Ok(Err("inner error"))
        result = r.flatten()

        assert is_err(result)
        assert result.error == "inner error"

    def test_flatten_err_returns_err(self) -> None:
        """Flatten on Err returns Err."""
        r: Result[Result[int, str], str] = Err("outer error")
        result = r.flatten()

        assert is_err(result)
        assert result.error == "outer error"

    def test_flatten_chains_multiple_levels(self) -> None:
        """Flatten can handle multiple levels of nesting."""
        r: Result[Result[int, str], str] = Ok(Ok(42))
        result = r.flatten().and_then(lambda x: Ok(Ok(x * 2))).flatten()

        assert is_ok(result)
        assert result.value == 84


class TestIsOkIsErr:
    """Tests for is_ok and is_err type guard functions."""

    def test_is_ok_returns_true_for_ok(self) -> None:
        """is_ok returns True for Ok values."""
        r: Result[int, str] = Ok(42)
        assert is_ok(r)
        assert not is_err(r)

    def test_is_err_returns_true_for_err(self) -> None:
        """is_err returns True for Err values."""
        r: Result[int, str] = Err("error")
        assert is_err(r)
        assert not is_ok(r)

    def test_is_ok_narrows_type(self) -> None:
        """is_ok can be used for type narrowing."""
        r: Result[int, str] = Ok(42)
        if is_ok(r):
            # Type checker should know r is Ok[int] here
            value: int = r.value
            assert value == 42

    def test_is_err_narrows_type(self) -> None:
        """is_err can be used for type narrowing."""
        r: Result[int, str] = Err("error")
        if is_err(r):
            # Type checker should know r is Err[str] here
            error: str = r.error
            assert error == "error"


class TestWrap:
    """Tests for the wrap decorator."""

    def test_wrap_on_successful_function(self) -> None:
        """Wrap returns Ok for successful function calls."""

        @wrap
        def divide(a: int, b: int) -> float:
            return a / b

        result: Result[float, Exception] = divide(10, 2)

        assert is_ok(result)
        assert result.value == pytest.approx(5.0)

    def test_wrap_on_function_that_raises(self) -> None:
        """Wrap returns Err for functions that raise exceptions."""

        @wrap
        def divide(a: int, b: int) -> float:
            return a / b

        result: Result[float, Exception] = divide(10, 0)

        assert is_err(result)
        assert isinstance(result.error, ZeroDivisionError)

    def test_wrap_preserves_exception_details(self) -> None:
        """Wrap preserves the exception object."""

        @wrap
        def raise_value_error() -> int:
            msg = "custom message"
            raise ValueError(msg)

        result: Result[int, Exception] = raise_value_error()

        assert is_err(result)
        assert isinstance(result.error, ValueError)
        assert str(result.error) == "custom message"

    def test_wrap_with_args_and_kwargs(self) -> None:
        """Wrap works with functions that take args and kwargs."""

        @wrap
        def complex_function(a: int, b: int, c: int = 0) -> int:
            if c == 0:
                msg = "c cannot be zero"
                raise ValueError(msg)
            return a + b + c

        ok_result: Result[int, Exception] = complex_function(1, 2, c=3)
        err_result: Result[int, Exception] = complex_function(1, 2)

        assert is_ok(ok_result)
        assert ok_result.value == 6
        assert is_err(err_result)


class TestWrapAsync:
    """Tests for the wrap_async decorator."""

    @pytest.mark.asyncio
    async def test_wrap_async_on_successful_function(self) -> None:
        """wrap_async returns Ok for successful async function calls."""

        @wrap_async
        async def async_divide(a: int, b: int) -> float:
            return a / b

        result: Result[float, Exception] = await async_divide(10, 2)

        assert is_ok(result)
        assert result.value == pytest.approx(5.0)

    @pytest.mark.asyncio
    async def test_wrap_async_on_function_that_raises(self) -> None:
        """wrap_async returns Err for async functions that raise exceptions."""

        @wrap_async
        async def async_divide(a: int, b: int) -> float:
            return a / b

        result: Result[float, Exception] = await async_divide(10, 0)

        assert is_err(result)
        assert isinstance(result.error, ZeroDivisionError)

    @pytest.mark.asyncio
    async def test_wrap_async_preserves_exception_details(self) -> None:
        """wrap_async preserves the exception object."""

        @wrap_async
        async def async_raise_value_error() -> int:
            msg = "async custom message"
            raise ValueError(msg)

        result: Result[int, Exception] = await async_raise_value_error()

        assert is_err(result)
        assert isinstance(result.error, ValueError)
        assert str(result.error) == "async custom message"

    @pytest.mark.asyncio
    async def test_wrap_async_with_args_and_kwargs(self) -> None:
        """wrap_async works with async functions that take args and kwargs."""

        @wrap_async
        async def async_complex_function(a: int, b: int, c: int = 0) -> int:
            if c == 0:
                msg = "c cannot be zero"
                raise ValueError(msg)
            return a + b + c

        ok_result: Result[int, Exception] = await async_complex_function(1, 2, c=3)
        err_result: Result[int, Exception] = await async_complex_function(1, 2)

        assert is_ok(ok_result)
        assert ok_result.value == 6
        assert is_err(err_result)


class TestRepr:
    """Tests for __repr__ methods."""

    def test_ok_repr(self) -> None:
        """Ok.__repr__ shows the value."""
        r = Ok(42)
        assert repr(r) == "Ok(42)"

    def test_ok_repr_with_string(self) -> None:
        """Ok.__repr__ shows string values with quotes."""
        r = Ok("hello")
        assert repr(r) == "Ok('hello')"

    def test_err_repr(self) -> None:
        """Err.__repr__ shows the error."""
        r = Err("error message")
        assert repr(r) == "Err('error message')"

    def test_err_repr_with_int(self) -> None:
        """Err.__repr__ shows non-string errors."""
        r = Err(404)
        assert repr(r) == "Err(404)"

    def test_err_repr_with_complex_str(self) -> None:
        """Err.__repr__ handles complex string errors."""
        r = Err("Line1\nLine2\tTabbed")
        assert repr(r) == "Err('Line1\\nLine2\\tTabbed')"


class TestPure:
    """Tests for the pure function."""

    def test_pure_creates_ok(self) -> None:
        """Pure creates an Ok result."""
        r = result.pure(42)

        assert is_ok(r)
        assert r.value == 42

    def test_pure_with_different_types(self) -> None:
        """Pure works with different value types."""
        r_str = result.pure("hello")
        r_list = result.pure([1, 2, 3])

        assert is_ok(r_str)
        assert r_str.value == "hello"
        assert is_ok(r_list)
        assert r_list.value == [1, 2, 3]


class TestEquality:
    """Tests for __eq__ and __hash__."""

    def test_ok_equals_ok_with_equal_value(self) -> None:
        assert Ok(42) == Ok(42)
        assert Ok(42) != Ok(43)

    def test_err_equals_err_with_equal_error(self) -> None:
        assert Err("e") == Err("e")
        assert Err("e") != Err("f")

    def test_ok_never_equals_err(self) -> None:
        assert Ok(1) != Err(1)
        assert Err(1) != Ok(1)

    def test_not_equal_to_bare_value(self) -> None:
        assert Ok(1) != 1
        assert Err("e") != "e"

    def test_equal_results_hash_equal(self) -> None:
        assert hash(Ok(1)) == hash(Ok(1))
        assert len({Ok(1), Ok(1), Err(1), Err(1)}) == 2

    def test_unhashable_value_is_unhashable(self) -> None:
        with pytest.raises(TypeError):
            _ = hash(Ok([1]))


class TestImmutability:
    """Ok and Err fields cannot be reassigned."""

    def test_ok_value_is_read_only(self) -> None:
        r = Ok(1)
        with pytest.raises(AttributeError):
            r.value = 2  # pyright: ignore[reportAttributeAccessIssue]

    def test_err_error_is_read_only(self) -> None:
        r = Err("e")
        with pytest.raises(AttributeError):
            r.error = "f"  # pyright: ignore[reportAttributeAccessIssue]

    def test_no_new_attributes(self) -> None:
        r = Ok(1)
        with pytest.raises(AttributeError):
            r.other = 2  # pyright: ignore[reportAttributeAccessIssue]


class TestPatternMatching:
    """Ok and Err support positional match patterns."""

    def test_match_ok_and_err(self) -> None:
        def describe(r: Result[int, str]) -> str:
            match r:
                case Ok(v):
                    return f"ok {v}"
                case Err(e):
                    return f"err {e}"

        assert describe(Ok(1)) == "ok 1"
        assert describe(Err("x")) == "err x"


class TestErrorTypeChanges:
    """map_err and or_else can change the error type of a Result."""

    def test_map_err_with_typed_function(self) -> None:
        def to_len(e: str) -> int:
            return len(e)

        r: Result[int, str] = Err("abc")
        assert r.map_err(to_len) == Err(3)

    def test_or_else_with_new_error_type(self) -> None:
        def recover(e: str) -> Result[int, int]:
            return Err(len(e))

        r: Result[int, str] = Err("abc")
        assert r.or_else(recover) == Err(3)


class TestWrapMetadata:
    """wrap and friends keep the wrapped function's metadata."""

    def test_wrap_keeps_name_and_doc(self) -> None:
        def noop() -> None:
            """Do nothing."""

        wrapped = wrap(noop)
        assert wrapped.__name__ == "noop"
        assert wrapped.__doc__ == "Do nothing."
        assert inspect.unwrap(wrapped) is noop

    def test_flat_wrap_keeps_name(self) -> None:
        def f() -> Result[int, str]:
            return Ok(1)

        assert flat_wrap(f).__name__ == "f"

    def test_wrap_async_keeps_name_and_stays_a_coroutine_function(self) -> None:
        async def f() -> int:
            return 1

        wrapped = wrap_async(f)
        assert wrapped.__name__ == "f"
        assert inspect.iscoroutinefunction(wrapped)

    @pytest.mark.asyncio
    async def test_flat_wrap_async(self) -> None:
        @flat_wrap_async
        async def returns_err() -> Result[int, str]:
            return Err("plain")

        @flat_wrap_async
        async def raises() -> Result[int, str]:
            msg = "boom"
            raise ValueError(msg)

        assert await returns_err() == Err("plain")
        r = await raises()
        assert is_err(r)
        assert isinstance(r.error, ValueError)
