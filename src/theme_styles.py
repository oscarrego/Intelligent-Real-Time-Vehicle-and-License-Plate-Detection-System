# src/theme_styles.py

LIGHT_TABLE_STYLE = """
QTableWidget {
    background-color: #ffffff;
    color: #000000;
    gridline-color: #cccccc;
}
QHeaderView::section {
    background-color: #eaeaea;
    color: #000000;
    padding: 6px;
    font-size: 14px;
    border: 1px solid #cccccc;
}
QTableCornerButton::section {
    background-color: #eaeaea;
    border: 1px solid #cccccc;
}
"""

DARK_TABLE_STYLE = """
QTableWidget {
    background-color: #1e1e1e;
    color: white;
    gridline-color: #444444;
}
QHeaderView::section {
    background-color: #2b2b2b;
    color: white;
    padding: 6px;
    font-size: 14px;
    border: 1px solid #444444;
}
QTableCornerButton::section {
    background-color: #2b2b2b;
    border: 1px solid #444444;
}
"""
