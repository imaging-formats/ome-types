from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from xsdata.formats.dataclass import context, parsers, serializers
from xsdata.formats.dataclass.serializers import config
from xsdata.utils.constants import return_input

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from pydantic import BaseModel
    from xsdata.formats.dataclass.models.elements import XmlMeta, XmlVar


class XmlContext(context.XmlContext):
    """Pydantic BaseModel ready xml context instance."""

    def __init__(
        self,
        element_name_generator: Callable = return_input,
        attribute_name_generator: Callable = return_input,
    ):
        super().__init__(
            element_name_generator, attribute_name_generator, "pydantic-basemodel"
        )


class SerializerConfig(config.SerializerConfig):
    # here to add `ignore_unset_attributes` support to XmlSerializer
    __slots__ = (
        *getattr(config.SerializerConfig, "__slots__", ()),
        "ignore_unset_attributes",
        "attribute_sort_key",
    )

    def __init__(self, **kwargs: Any) -> None:
        self.ignore_unset_attributes = kwargs.pop("ignore_unset_attributes", False)
        self.attribute_sort_key = kwargs.pop("attribute_sort_key", None)
        super().__init__(**kwargs)


@dataclass
class XmlParser(parsers.XmlParser):
    context: XmlContext = field(default_factory=XmlContext)


@dataclass
class XmlSerializer(serializers.XmlSerializer):
    context: XmlContext = field(default_factory=XmlContext)

    # These are classmethods in xsdata, but we need `self.config`.

    def next_value(  # type: ignore[override]
        self, obj: BaseModel, meta: XmlMeta
    ) -> Iterator[tuple[XmlVar, Any]]:
        """Skip unset values if `ignore_unset_attributes`."""
        ignore_unset = getattr(self.config, "ignore_unset_attributes", False)
        for var, value in super().next_value(obj, meta):
            if ignore_unset and var.name not in obj.model_fields_set:
                continue
            yield var, value

    def next_attribute(  # type: ignore[override]
        self, obj: BaseModel, meta: XmlMeta, *args: Any
    ) -> Iterator[tuple[str, Any]]:
        """Skip unset attributes and sort them, depending on the config."""
        attrs = super().next_attribute(obj, meta, *args)
        vars_ = meta.get_attribute_vars()

        if getattr(self.config, "ignore_unset_attributes", False):
            unset = {v.qname for v in vars_ if v.name not in obj.model_fields_set}
            attrs = (attr for attr in attrs if attr[0] not in unset)

        if sort_key := getattr(self.config, "attribute_sort_key", None):
            order = {v.qname: i for i, v in enumerate(sorted(vars_, key=sort_key))}
            # attributes that aren't fields, like xsi:type, go last
            attrs = iter(sorted(attrs, key=lambda attr: order.get(attr[0], len(order))))

        return attrs


@dataclass
class JsonParser(parsers.JsonParser):
    context: XmlContext = field(default_factory=XmlContext)


@dataclass
class JsonSerializer(serializers.JsonSerializer):
    context: XmlContext = field(default_factory=XmlContext)


@dataclass
class UserXmlParser(parsers.UserXmlParser):
    context: XmlContext = field(default_factory=XmlContext)
