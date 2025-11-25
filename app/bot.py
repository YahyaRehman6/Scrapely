from functools import wraps
from typing import Optional, Union, List, Any, Callable

from botasaurus.browser import Driver, Wait

try:
    from .schemas import ErrorType, Element
    from .config import logger
except ImportError:
    from schemas import ErrorType, Element
    from config import logger

import uuid


class ElementEntry:
    __slots__ = ("element", "selector", "tab")

    def __init__(self, element, selector):
        self.element = element
        self.selector = selector
        self.tab = element._tab


class ElementCache:
    """High-performance cache for storing browser elements by UUID."""

    __slots__ = ("_cache",)

    def __init__(self):
        self._cache = {}

    def store(self, selector: str, element) -> str:
        """Store element and return UUID."""
        element_uuid = uuid.uuid4().hex  # faster than str(uuid.uuid4())
        self._cache[element_uuid] = ElementEntry(element, selector)
        return element_uuid

    def get(self, element_uuid: str):
        """Retrieve element by UUID."""
        try:
            return self._cache[element_uuid].element
        except KeyError:
            raise KeyError(f"Element {element_uuid} not found in cache")

    def get_selector(self, element_uuid: str) -> str:
        """Retrieve selector by UUID."""
        try:
            return self._cache[element_uuid].selector
        except KeyError:
            raise KeyError(f"Element {element_uuid} not found in cache")

    def remove(self, element_uuid: str):
        """Remove cached element."""
        self._cache.pop(element_uuid, None)

    def exists(self, element_uuid: str) -> bool:
        """Check existence."""
        return element_uuid in self._cache


def handle_errors(default_return=None):
    """Decorator for consistent error handling"""

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(self, *args, **kwargs):
            try:
                return func(self, *args, **kwargs)
            except Exception as e:
                logger.error(f"{func.__name__} failed: {e}")
                return default_return

        return wrapper

    return decorator


class BotasaurusBrowser:
    """Enhanced browser automation with streamlined interface"""

    def __init__(self, headless: bool = True):
        self._cache = ElementCache()
        self.driver = Driver(headless=headless)
        self.is_initialized = True

    def _resolve_element(
            self,
            selector: Optional[str] = None,
            element_id: Optional[str] = None,
            timeout: Optional[int] = None,
            return_raw: bool = False
    ):
        """
        Universal element resolver - handles both selector and cached element_id

        Args:
            selector: CSS selector string
            element_id: Cached element UUID
            timeout: Wait timeout in seconds
            return_raw: Return raw element without wrapping
        """
        if element_id:
            try:
                return self._cache.get(element_id)
            except KeyError:
                logger.error(f"Element {element_id} not found in cache")
                return None

        if selector:
            return self._find_element(selector, timeout, return_raw=return_raw)

        return None

    def _find_element(
            self,
            selector: str,
            timeout: Optional[int] = None,
            parent=None,
            multiple: bool = False,
            return_raw: bool = False
    ):
        """Internal element finder with flexible options"""
        parent = parent or self.driver
        wait_time = timeout if timeout else Wait.SHORT

        try:
            if multiple:
                elements = parent.select_all(selector, wait=wait_time)
                if return_raw:
                    return elements
                return [Element(id=self._cache.store(selector, el), selector=selector)
                        for el in elements]

            if timeout:
                element = parent.wait_for_element(selector, timeout)
            else:
                element = parent.select(selector=selector)

            if return_raw:
                return element
            return Element(id=self._cache.store(selector, element), selector=selector)

        except Exception as e:
            logger.info(f"Element not found: {selector}, Error: {e}")
            return None

    @handle_errors(default_return=False)
    def goto(self, url: str, timeout: int = 15, wait_for_load: bool = True) -> bool:
        """Navigate to URL"""
        self.driver.get(url, wait=timeout)
        if wait_for_load:
            return self.driver.wait_for_page_to_be(url, wait=timeout)
        return True

    @handle_errors(default_return=False)
    def wait_for_page(self, url: str, timeout: Optional[int] = None) -> bool:
        """Wait for specific page URL"""
        if timeout:
            self.driver.wait_for_page_to_be(url, wait=timeout)
        else:
            self.driver.wait_for_page_to_be(url)
        return True

    @handle_errors(default_return="")
    def current_url(self) -> str:
        """Get current page URL"""
        return self.driver.current_url

    @handle_errors(default_return=None)
    def find(
            self,
            selector: Optional[str] = None,
            element_id: Optional[str] = None,
            timeout: Optional[int] = None,
            multiple: bool = False
    ) -> Union[Element, List[Element], None]:
        """
        Universal element finder

        Args:
            selector: CSS selector
            element_id: Parent element UUID from cache
            timeout: Wait timeout
            multiple: Return all matching elements
        """
        if element_id and not selector:
            # Just retrieving cached element
            return Element(id=element_id, selector=self._cache.get_selector(element_id))

        parent = self.driver if not element_id else self._cache.get(element_id)
        if not parent:
            return None

        return self._find_element(selector, timeout, parent=parent, multiple=multiple)

    @handle_errors(default_return=False)
    def exists(
            self,
            selector: Optional[str] = None,
            element_id: Optional[str] = None
    ) -> bool:
        """Check if element exists"""
        if element_id:
            return self._cache.exists(element_id)
        return bool(self.find(selector))

    # ============ Element Interaction Methods ============

    @handle_errors(default_return=False)
    def click(
            self,
            selector: Optional[str] = None,
            element_id: Optional[str] = None,
            timeout: Optional[int] = None
    ) -> bool:
        """Click element"""
        el = self._resolve_element(selector, element_id, timeout, return_raw=True)
        if not el:
            return False
        el.click()
        return True

    @handle_errors(default_return=False)
    def type(
            self,
            text: str,
            selector: Optional[str] = None,
            element_id: Optional[str] = None,
            timeout: Optional[int] = None,
            clear: bool = False
    ) -> bool:
        """Type text into input field"""
        el = self._resolve_element(selector, element_id, timeout, return_raw=True)
        if not el:
            return False
        if clear:
            el.clear()
        el.type(text)
        return True

    @handle_errors(default_return=False)
    def scroll_to(
            self,
            selector: Optional[str] = None,
            element_id: Optional[str] = None,
            timeout: Optional[int] = None
    ) -> bool:
        """Scroll element into view"""
        el = self._resolve_element(selector, element_id, timeout, return_raw=True)
        if not el:
            return False
        el.scroll_into_view()
        return True

    @handle_errors(default_return=None)
    def get_attr(
            self,
            attribute: str,
            selector: Optional[str] = None,
            element_id: Optional[str] = None,
            timeout: Optional[int] = None
    ) -> Optional[str]:
        """Get element attribute"""
        el = self._resolve_element(selector, element_id, timeout, return_raw=True)
        if not el:
            return None
        return el.get_attribute(attribute)

    @handle_errors(default_return="")
    def get_text(
            self,
            selector: Optional[str] = None,
            element_id: Optional[str] = None,
            timeout: Optional[int] = None
    ) -> str:
        """Get element text content"""
        if element_id:
            el = self._cache.get(element_id)
            return el.text

        if timeout:
            return self.driver.get_text(selector=selector, wait=timeout)
        return self.driver.get_text(selector=selector)

    @handle_errors(default_return=False)
    def select_option(
            self,
            selector: str,
            index: Optional[int] = None,
            value: Optional[str] = None,
            timeout: int = 10
    ) -> bool:
        """Select option from dropdown"""
        logger.info("here...")
        result = self.driver.select_option(
            selector=selector,
            index=index,
            value=value,
            wait=timeout
        )
        return True

    @handle_errors(default_return=False)
    def click_xpath(self, xpath: str) -> bool:
        """Click element by XPath using JavaScript"""
        js = f"""
        const el = document.evaluate("{xpath}", document, null, 
            XPathResult.FIRST_ORDERED_NODE_TYPE, null).singleNodeValue;
        if (el) {{
            el.scrollIntoView({{behavior: 'smooth', block: 'center'}});
            el.click();
            return true;
        }}
        return false;
        """
        return bool(self.driver.run_js(js))

    @handle_errors(default_return=None)
    def run_js(self, script: str, *args) -> Any:
        """Execute JavaScript in browser context"""
        return self.driver.run_js(script, *args)

    @handle_errors(default_return=None)
    def run_js_on_element(
            self,
            script: str,
            selector: Optional[str] = None,
            element_id: Optional[str] = None,
            timeout: Optional[int] = None
    ) -> Any:
        """Execute JavaScript on specific element"""
        el = self._resolve_element(selector, element_id, timeout, return_raw=True)
        if not el:
            return None
        return el.run_js(script)

    @handle_errors(default_return=None)
    def get_shadow_root(
            self,
            selector: Optional[str] = None,
            element_id: Optional[str] = None,
            timeout: int = Wait.SHORT
    ) -> Optional[str]:
        """Get shadow root element and cache it"""
        el = self._resolve_element(selector, element_id, timeout, return_raw=True)
        if not el:
            return None

        selector = selector or self._cache.get_selector(element_id)
        shadow_root = el.get_shadow_root()
        return self._cache.store(selector, shadow_root)

    @handle_errors(default_return=False)
    def drag_and_drop_to(
            self,
            draggable: str,
            droppable: str,
            timeout: int = Wait.SHORT
    ):
        draggable = self._find_element(draggable, timeout=timeout, return_raw=True)
        droppable = self._find_element(droppable, timeout=timeout, return_raw=True)

        if draggable and droppable:
            draggable.drag_and_drop_to(droppable)
            return True
        return False

    def close(self):
        """Close browser safely"""
        try:
            if hasattr(self, 'driver'):
                self.driver.close()
        except Exception as e:
            logger.error(f"Error closing browser: {e}")

    def __enter__(self):
        """Context manager support"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Ensure browser closes on context exit"""
        self.close()
