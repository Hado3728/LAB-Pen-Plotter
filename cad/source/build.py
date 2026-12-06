"""Regenerate everything: python build.py   (needs: pip install cadquery ezdxf)
Optional: python check.py (interference), python sweep.py (travel extremes)."""
import export
export.OUT = __import__("os").path.abspath(__import__("os").path.join(__import__("os").path.dirname(__file__), ".."))
export.main()
