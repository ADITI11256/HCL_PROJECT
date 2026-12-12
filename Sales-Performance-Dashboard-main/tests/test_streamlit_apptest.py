"""Real Streamlit AppTest integration tests across all 6 pages and interactive filters."""

from __future__ import annotations

from pathlib import Path
import unittest

try:
    from streamlit.testing.v1 import AppTest
    HAS_STREAMLIT = True
except ImportError:
    HAS_STREAMLIT = False


APP_FILE = str(Path(__file__).resolve().parent.parent / "app" / "streamlit_app.py")


@unittest.skipUnless(HAS_STREAMLIT, "streamlit package not installed")
class TestStreamlitLiveApp(unittest.TestCase):
    def test_all_pages_and_filter_interactions(self) -> None:
        at = AppTest.from_file(APP_FILE, default_timeout=20)
        at.run()
        self.assertFalse(at.exception, f"Initial load raised exception: {at.exception}")
        self.assertFalse(at.error, f"Initial load rendered error banner: {at.error}")

        # Verify all 6 pages render cleanly when selected via sidebar radio
        pages = [
            "Dashboard Overview",
            "Sales Trends",
            "Product Performance",
            "Regional Performance",
            "Data Quality Report",
            "Business Insights",
        ]
        for page_name in pages:
            at.radio(key="nav_page").set_value(page_name).run()
            self.assertFalse(at.exception, f"Page {page_name} raised exception: {at.exception}")
            self.assertFalse(at.error, f"Page {page_name} rendered error: {at.error}")

        # Verify Product Performance controls (slider & checkbox)
        at.radio(key="nav_page").set_value("Product Performance").run()
        at.slider(key="top_n_slider").set_value(5).run()
        at.checkbox(key="exclude_fees_chk").set_value(False).run()
        self.assertFalse(at.exception)

        # Verify filter interaction updates header / filtered record count
        at.radio(key="nav_page").set_value("Dashboard Overview").run()
        initial_header = " ".join(m.value for m in at.markdown)

        regions = at.multiselect(key="filter_regions").options
        categories = at.multiselect(key="filter_categories").options
        at.multiselect(key="filter_regions").set_value([regions[0]]).run()
        at.multiselect(key="filter_categories").set_value([categories[0]]).run()
        self.assertFalse(at.exception)

        filtered_header = " ".join(m.value for m in at.markdown)
        self.assertNotEqual(initial_header, filtered_header)

        # Verify empty filter state triggers warning cleanly (not crash)
        at.multiselect(key="filter_regions").set_value([]).run()
        self.assertFalse(at.exception)
        self.assertTrue(len(at.warning) >= 1)

        # Verify Reset All Filters restores all regions
        at.button(key="reset_filters_btn").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(set(at.multiselect(key="filter_regions").value), set(regions))


if __name__ == "__main__":
    unittest.main()
