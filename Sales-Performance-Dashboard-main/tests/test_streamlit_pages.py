"""Verification tests exercising all 6 page render functions in app/streamlit_app.py."""

from __future__ import annotations

import importlib
import sys
import types
import unittest
from unittest.mock import MagicMock


def _build_streamlit_stub(selected_page: str = "Dashboard Overview") -> types.ModuleType:
    """Create a minimal Streamlit stub so all 6 page render functions can execute without a server."""
    st_mod = types.ModuleType("streamlit")

    class _Ctx:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def metric(self, *args, **kwargs):
            return st_mod.metric(*args, **kwargs)

    st_mod.set_page_config = MagicMock()
    st_mod.markdown = MagicMock()
    st_mod.title = MagicMock()
    st_mod.caption = MagicMock()
    st_mod.subheader = MagicMock()
    st_mod.divider = MagicMock()
    st_mod.metric = MagicMock()
    st_mod.info = MagicMock()
    st_mod.warning = MagicMock()
    st_mod.error = MagicMock()
    st_mod.dataframe = MagicMock()
    st_mod.plotly_chart = MagicMock()
    st_mod.download_button = MagicMock()
    st_mod.button = MagicMock(return_value=False)
    st_mod.session_state = {}
    st_mod.radio = MagicMock(return_value=selected_page)
    st_mod.selectbox = MagicMock(side_effect=lambda label, opts, **kw: opts[0])
    st_mod.multiselect = MagicMock(side_effect=lambda label, options, default=None, **kw: default or list(options))
    st_mod.date_input = MagicMock(side_effect=lambda label, value, **kw: value)
    st_mod.slider = MagicMock(side_effect=lambda label, min_value, max_value, value, **kw: value)
    st_mod.checkbox = MagicMock(side_effect=lambda label, value=True, **kw: value)
    st_mod.spinner = MagicMock(side_effect=lambda *a, **kw: _Ctx())
    st_mod.sidebar = _Ctx()
    st_mod.columns = MagicMock(side_effect=lambda spec: [_Ctx() for _ in range(spec if isinstance(spec, int) else len(spec))])
    st_mod.cache_data = lambda **kw: (lambda fn: fn)
    return st_mod


class TestStreamlitPages(unittest.TestCase):
    def test_all_six_pages_render_without_error(self) -> None:
        pages = [
            "Dashboard Overview",
            "Sales Trends",
            "Product Performance",
            "Regional Performance",
            "Data Quality Report",
            "Business Insights",
        ]

        original_st = sys.modules.get("streamlit")
        try:
            for page in pages:
                sys.modules["streamlit"] = _build_streamlit_stub(selected_page=page)
                if "app.streamlit_app" in sys.modules:
                    del sys.modules["app.streamlit_app"]
                app_mod = importlib.import_module("app.streamlit_app")
                app_mod.main()
                # Confirm page header rendered for the active page and no error banner fired
                app_mod.st.error.assert_not_called()
                if page != "Data Quality Report":
                    self.assertTrue(
                        app_mod.st.plotly_chart.called or app_mod.st.markdown.called,
                        f"Page '{page}' produced no visual output",
                    )
        finally:
            if original_st is not None:
                sys.modules["streamlit"] = original_st
            else:
                sys.modules.pop("streamlit", None)
            sys.modules.pop("app.streamlit_app", None)


if __name__ == "__main__":
    unittest.main()
