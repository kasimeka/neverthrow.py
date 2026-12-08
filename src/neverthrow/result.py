import functools
from collections.abc import Awaitable, Callable
from typing import Never, TypeIs, final, override

type Result[T, E] = Ok[T] | Err[E]


def is_ok[T, E](r: Result[T, E]) -> TypeIs[Ok[T]]:
    return isinstance(r, Ok)


def is_err[T, E](r: Result[T, E]) -> TypeIs[Err[E]]:
    return isinstance(r, Err)


def wrap[**P, T](func: Callable[P, T]) -> Callable[P, Result[T, Exception]]:
    @functools.wraps(func)
    def decorator(*args: P.args, **kwargs: P.kwargs) -> Result[T, Exception]:
        try:
            return Ok(func(*args, **kwargs))
        except Exception as e:  # ruff: ignore[blind-except] - turning any exception into Err is the point
            return Err(e)

    return decorator


def flat_wrap[**P, T, E](
    func: Callable[P, Result[T, E]],
) -> Callable[P, Result[T, E | Exception]]:
    @functools.wraps(func)
    def decorator(*args: P.args, **kwargs: P.kwargs) -> Result[T, E | Exception]:
        try:
            return func(*args, **kwargs)
        except Exception as e:  # ruff: ignore[blind-except] - turning any exception into Err is the point
            return Err(e)

    return decorator


def wrap_async[**P, T](
    func: Callable[P, Awaitable[T]],
) -> Callable[P, Awaitable[Result[T, Exception]]]:
    @functools.wraps(func)
    async def decorator(*args: P.args, **kwargs: P.kwargs) -> Result[T, Exception]:
        try:
            return Ok(await func(*args, **kwargs))
        except Exception as e:  # ruff: ignore[blind-except] - turning any exception into Err is the point
            return Err(e)

    return decorator


def flat_wrap_async[**P, T, E](
    func: Callable[P, Awaitable[Result[T, E]]],
) -> Callable[P, Awaitable[Result[T, E | Exception]]]:
    @functools.wraps(func)
    async def decorator(*args: P.args, **kwargs: P.kwargs) -> Result[T, E | Exception]:
        try:
            return await func(*args, **kwargs)
        except Exception as e:  # ruff: ignore[blind-except] - turning any exception into Err is the point
            return Err(e)

    return decorator


def pure[T, E = Never](value: T) -> Result[T, E]:
    return Ok(value)


# both variants must stay covariant in their type parameter:
# - callbacks that a variant never calls take `Never`, so any callable fits.
# - fields are read-only properties. not frozen dataclasses: on 3.13+ type
#   checkers synthesize `__replace__(**changes: T)`, which makes T invariant.


@final
class Ok[T]:
    __slots__ = ("_value",)
    __match_args__ = ("value",)

    def __init__(self, value: T) -> None:
        self._value = value

    @property
    def value(self) -> T:
        return self._value

    @override
    def __repr__(self) -> str:
        return f"Ok({self._value!r})"

    @override
    def __eq__(self, other: object) -> bool:
        return isinstance(other, Ok) and self._value == other._value

    @override
    def __hash__(self) -> int:
        return hash((Ok, self._value))

    def and_then[NewT = Never, NewE = Never](
        self, func: Callable[[T], Result[NewT, NewE]]
    ) -> Result[NewT, NewE]:
        return func(self.value)

    def map[NewT](self, func: Callable[[T], NewT]) -> Ok[NewT]:
        return Ok(func(self.value))

    def map_err(self, _func: Callable[[Never], object]) -> Ok[T]:
        return self

    def or_else(self, _func: Callable[[Never], object]) -> Ok[T]:
        return self

    def unwrap_or(self, _default: object) -> T:
        return self.value

    def unwrap_or_else(self, _func: Callable[[Never], object]) -> T:
        return self.value

    def inspect(self, func: Callable[[T], object]) -> Ok[T]:
        _ = func(self.value)
        return self

    def inspect_err(self, _func: Callable[[Never], object]) -> Ok[T]:
        return self

    def flatten[InnerT = Never, InnerE = Never](
        self: Ok[Result[InnerT, InnerE]],
    ) -> Result[InnerT, InnerE]:
        return self.value


@final
class Err[E]:
    __slots__ = ("_error",)
    __match_args__ = ("error",)

    def __init__(self, error: E) -> None:
        self._error = error

    @property
    def error(self) -> E:
        return self._error

    @override
    def __repr__(self) -> str:
        return f"Err({self._error!r})"

    @override
    def __eq__(self, other: object) -> bool:
        return isinstance(other, Err) and self._error == other._error

    @override
    def __hash__(self) -> int:
        return hash((Err, self._error))

    def and_then(self, _func: Callable[[Never], object]) -> Err[E]:
        return self

    def map(self, _func: Callable[[Never], object]) -> Err[E]:
        return self

    def map_err[NewE](self, func: Callable[[E], NewE]) -> Err[NewE]:
        return Err(func(self.error))

    def or_else[NewT = Never, NewE = Never](
        self, func: Callable[[E], Result[NewT, NewE]]
    ) -> Result[NewT, NewE]:
        return func(self.error)

    def unwrap_or[T](self, default: T) -> T:  # ruff: ignore[no-self-use] - mirrors Ok.unwrap_or
        return default

    def unwrap_or_else[T](self, func: Callable[[E], T]) -> T:
        return func(self.error)

    def inspect(self, _func: Callable[[Never], object]) -> Err[E]:
        return self

    def inspect_err(self, func: Callable[[E], object]) -> Err[E]:
        _ = func(self.error)
        return self

    def flatten(self) -> Err[E]:
        return self
