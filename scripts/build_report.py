"""
Generates the complete 8-page (+1 hidden Category Drillthrough page) PBIR report
for Olist E-Commerce Intelligence Platform under:
  powerbi/reports/Olist_Intelligence.Report/
and exports the custom theme JSON to:
  powerbi/themes/olist_executive_theme.json
"""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
REPORT_DIR = BASE_DIR / "powerbi" / "reports" / "Olist_Intelligence.Report"
DEF_DIR = REPORT_DIR / "definition"
PAGES_DIR = DEF_DIR / "pages"
REG_RES_DIR = REPORT_DIR / "StaticResources" / "RegisteredResources"
THEME_EXPORT_PATH = BASE_DIR / "powerbi" / "themes" / "olist_executive_theme.json"

THEME_GUID = "c841b9e2-4a7d-4e3f-9b21-100000000002"
THEME_FILENAME = f"OlistExecutive-{THEME_GUID}.json"

SCHEMA_PAGE = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json"
SCHEMA_PAGES = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json"
SCHEMA_REPORT = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.3.0/schema.json"
SCHEMA_VISUAL = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.9.0/schema.json"


def det_hex(seed: str, length: int = 20) -> str:
    return hashlib.sha256(seed.encode("utf-8")).hexdigest()[:length]


def lit(val: str) -> Dict[str, Any]:
    return {"expr": {"Literal": {"Value": val}}}


def solid(hex_color: str) -> Dict[str, Any]:
    return {"solid": {"color": lit(f"'{hex_color}'")}}


def col_expr(entity: str, prop: str) -> Dict[str, Any]:
    return {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def meas_expr(entity: str, prop: str) -> Dict[str, Any]:
    return {"Measure": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def col_proj(entity: str, prop: str, display: Optional[str] = None) -> Dict[str, Any]:
    return {
        "field": col_expr(entity, prop),
        "queryRef": f"{entity}.{prop}",
        "nativeQueryRef": display or prop,
    }


def meas_proj(entity: str, prop: str, display: Optional[str] = None) -> Dict[str, Any]:
    return {
        "field": meas_expr(entity, prop),
        "queryRef": f"{entity}.{prop}",
        "nativeQueryRef": display or prop,
    }


def vco_card_style(title: str, subtitle: str = "") -> Dict[str, Any]:
    vco: Dict[str, Any] = {
        "title": [{
            "properties": {
                "show": lit("true"),
                "text": lit(f"'{title}'"),
                "fontSize": lit("13D"),
                "fontFamily": lit("'Segoe UI Semibold'"),
                "fontColor": solid("#0F172A"),
            }
        }],
        "background": [{"properties": {"show": lit("true"), "color": solid("#FFFFFF"), "transparency": lit("0D")}}],
        "border": [{"properties": {"show": lit("true"), "color": solid("#E2E8F0"), "radius": lit("8D"), "width": lit("1D")}}],
        "padding": [{
            "properties": {
                "top": lit("10D"), "bottom": lit("10D"),
                "left": lit("14D"), "right": lit("14D"),
            }
        }],
    }
    if subtitle:
        vco["subTitle"] = [{
            "properties": {
                "show": lit("true"),
                "text": lit(f"'{subtitle}'"),
                "fontSize": lit("10D"),
                "fontColor": solid("#64748B"),
            }
        }]
    return vco


def make_theme() -> Dict[str, Any]:
    return {
        "$schema": "https://raw.githubusercontent.com/microsoft/powerbi-desktop-samples/main/Report%20Theme%20JSON%20Schema/reportThemeSchema-2.153.json",
        "name": THEME_FILENAME,
        "dataColors": [
            "#1E40AF",
            "#0D9488",
            "#D97706",
            "#DC2626",
            "#3B82F6",
            "#64748B",
            "#7C3AED",
            "#0F172A",
        ],
        "background": "#FFFFFF",
        "foreground": "#0F172A",
        "tableAccent": "#1E40AF",
        "good": "#0D9488",
        "neutral": "#D97706",
        "bad": "#DC2626",
        "maximum": "#1E40AF",
        "center": "#3B82F6",
        "minimum": "#DBEAFE",
        "null": "#94A3B8",
        "textClasses": {
            "callout": {"fontSize": 26, "fontFace": "Segoe UI Semibold", "color": "#0F172A"},
            "title": {"fontSize": 13, "fontFace": "Segoe UI Semibold", "color": "#0F172A"},
            "header": {"fontSize": 11, "fontFace": "Segoe UI Semibold", "color": "#1E293B"},
            "label": {"fontSize": 10, "fontFace": "Segoe UI", "color": "#475569"},
        },
        "visualStyles": {
            "*": {
                "*": {
                    "border": [{"show": True, "color": {"solid": {"color": "#E2E8F0"}}, "radius": 8}],
                    "dropShadow": [{"show": False}],
                    "padding": [{"top": 8, "bottom": 8, "left": 8, "right": 8}],
                    "visualHeader": [{"show": True, "transparency": 100}],
                }
            },
            "textbox": {
                "*": {
                    "padding": [{"top": 0, "bottom": 0, "left": 0, "right": 0}],
                    "background": [{"show": False}],
                    "border": [{"show": False}],
                }
            },
            "cardVisual": {
                "*": {
                    "value": [{"bold": True, "fontSize": 24, "fontColor": {"solid": {"color": "#0F172A"}}, "$id": "default"}],
                    "label": [{"show": True, "fontSize": 11, "fontColor": {"solid": {"color": "#475569"}}, "$id": "default"}],
                    "cardCalloutArea": [{"paddingUniform": 0}],
                    "title": [{"show": False}],
                }
            },
            "tableEx": {
                "*": {
                    "columnHeaders": [{
                        "autoSizeColumnWidth": True,
                        "columnAdjustment": "growToFit",
                        "backColor": {"solid": {"color": "#F1F5F9"}},
                        "fontColor": {"solid": {"color": "#0F172A"}},
                        "bold": True,
                        "fontSize": 10,
                    }],
                    "values": [{
                        "backColorPrimary": {"solid": {"color": "#FFFFFF"}},
                        "backColorSecondary": {"solid": {"color": "#F8FAFC"}},
                        "fontColorPrimary": {"solid": {"color": "#0F172A"}},
                        "fontColorSecondary": {"solid": {"color": "#0F172A"}},
                        "fontSize": 9,
                    }],
                }
            },
            "pivotTable": {
                "*": {
                    "columnHeaders": [{
                        "autoSizeColumnWidth": True,
                        "columnAdjustment": "growToFit",
                        "backColor": {"solid": {"color": "#F1F5F9"}},
                        "fontColor": {"solid": {"color": "#0F172A"}},
                        "bold": True,
                        "fontSize": 10,
                    }],
                    "values": [{
                        "backColorPrimary": {"solid": {"color": "#FFFFFF"}},
                        "backColorSecondary": {"solid": {"color": "#F8FAFC"}},
                        "fontColorPrimary": {"solid": {"color": "#0F172A"}},
                        "fontColorSecondary": {"solid": {"color": "#0F172A"}},
                        "fontSize": 9,
                    }],
                }
            },
            "slicer": {
                "*": {
                    "header": [{"fontFamily": "Segoe UI Semibold", "textSize": 10, "fontColor": {"solid": {"color": "#334155"}}}],
                    "items": [{"fontFamily": "Segoe UI", "textSize": 9, "fontColor": {"solid": {"color": "#0F172A"}}}],
                }
            },
        },
    }


def make_textbox(seed: str, x: int, y: int, w: int, h: int, z: int, title: str, subtitle: str = "") -> Dict[str, Any]:
    paras = [{
        "textRuns": [{
            "value": title,
            "textStyle": {"fontFamily": "Segoe UI Semibold", "fontSize": "22px", "color": "#0F172A"},
        }],
        "horizontalTextAlignment": "left",
    }]
    if subtitle:
        paras.append({
            "textRuns": [{
                "value": subtitle,
                "textStyle": {"fontFamily": "Segoe UI", "fontSize": "12px", "color": "#475569"},
            }],
            "horizontalTextAlignment": "left",
        })
    return {
        "$schema": SCHEMA_VISUAL,
        "name": det_hex(seed),
        "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z},
        "visual": {
            "visualType": "textbox",
            "objects": {"general": [{"properties": {"paragraphs": paras}}]},
            "visualContainerObjects": {
                "background": [{"properties": {"show": lit("false")}}],
                "border": [{"properties": {"show": lit("false")}}],
                "padding": [{"properties": {"top": lit("0D"), "bottom": lit("0D"), "left": lit("0D"), "right": lit("0D")}}],
            },
        },
    }


def make_slicer(seed: str, x: int, y: int, w: int, h: int, z: int, entity: str, prop: str, label: str) -> Dict[str, Any]:
    return {
        "$schema": SCHEMA_VISUAL,
        "name": det_hex(seed),
        "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z},
        "visual": {
            "visualType": "slicer",
            "query": {"queryState": {"Values": {"projections": [col_proj(entity, prop, label)]}}},
            "objects": {
                "data": [{"properties": {"mode": lit("'Dropdown'")}}],
                "header": [{"properties": {"show": lit("true"), "text": lit(f"'{label}'")}}],
            },
            "visualContainerObjects": {
                "background": [{"properties": {"show": lit("true"), "color": solid("#FFFFFF")}}],
                "border": [{"properties": {"show": lit("true"), "color": solid("#CBD5E1"), "radius": lit("6D")}}],
                "padding": [{"properties": {"top": lit("6D"), "bottom": lit("6D"), "left": lit("8D"), "right": lit("8D")}}],
            },
        },
    }


def make_page_navigator(seed: str, x: int, y: int, w: int, h: int, z: int) -> Dict[str, Any]:
    return {
        "$schema": SCHEMA_VISUAL,
        "name": det_hex(seed),
        "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z},
        "visual": {
            "visualType": "pageNavigator",
            "objects": {
                "pages": [{"properties": {"showHiddenPages": lit("false"), "showTooltipPages": lit("false")}}],
                "layout": [{"properties": {"orientation": lit("0"), "cellPadding": lit("6L")}}],
                "text": [
                    {"properties": {"show": lit("true")}},
                    {"properties": {"fontSize": lit("10D"), "fontColor": solid("#334155")}, "selector": {"id": "default"}},
                    {"properties": {"fontSize": lit("10D"), "fontColor": solid("#1E40AF"), "bold": lit("true")}, "selector": {"id": "selected"}},
                ],
                "fill": [
                    {"properties": {"show": lit("true")}},
                    {"properties": {"fillColor": solid("#FFFFFF")}, "selector": {"id": "default"}},
                    {"properties": {"fillColor": solid("#EFF6FF")}, "selector": {"id": "selected"}},
                ],
                "accentBar": [
                    {"properties": {"show": lit("true")}},
                    {"properties": {"color": solid("#CBD5E1"), "width": lit("2D"), "position": lit("'Bottom'")}, "selector": {"id": "default"}},
                    {"properties": {"color": solid("#1E40AF"), "width": lit("3D"), "position": lit("'Bottom'")}, "selector": {"id": "selected"}},
                ],
                "outline": [{"properties": {"show": lit("false")}}],
            },
            "visualContainerObjects": {
                "background": [{"properties": {"show": lit("false")}}],
                "border": [{"properties": {"show": lit("false")}}],
                "padding": [{"properties": {"top": lit("0D"), "bottom": lit("0D"), "left": lit("0D"), "right": lit("0D")}}],
            },
        },
    }


def make_back_button(seed: str, x: int, y: int, w: int, h: int, z: int) -> Dict[str, Any]:
    return {
        "$schema": SCHEMA_VISUAL,
        "name": det_hex(seed),
        "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z},
        "visual": {
            "visualType": "actionButton",
            "objects": {
                "text": [
                    {"properties": {"show": lit("true")}},
                    {"properties": {"text": lit("'Back'"), "fontSize": lit("11D"), "fontColor": solid("#FFFFFF"), "horizontalAlignment": lit("'center'")}, "selector": {"id": "default"}},
                ],
                "icon": [
                    {"properties": {"show": lit("true")}},
                    {"properties": {"shapeType": lit("'back'"), "placement": lit("'left'")}, "selector": {"id": "default"}},
                ],
                "fill": [
                    {"properties": {"show": lit("true")}},
                    {"properties": {"fillColor": solid("#1E40AF")}, "selector": {"id": "default"}},
                ],
                "outline": [{"properties": {"show": lit("false")}}],
                "shape": [
                    {"properties": {"tileShape": lit("'rectangleRounded'"), "roundEdge": lit("8L")}},
                    {"properties": {"tileShape": lit("'rectangleRounded'")}, "selector": {"id": "default"}},
                ],
            },
            "visualContainerObjects": {
                "background": [{"properties": {"show": lit("false")}}],
                "border": [{"properties": {"show": lit("false")}}],
                "visualLink": [{"properties": {"show": lit("true"), "type": lit("'Back'")}}],
            },
            "drillFilterOtherVisuals": True,
        },
        "howCreated": "InsertVisualButton",
    }


def make_kpi_strip(
    seed: str,
    y: int,
    measures: List[tuple[str, str, str]],
    accent_color: str = "#1E40AF",
    exact_units: bool = False,
) -> Dict[str, Any]:
    projs = [meas_proj(tbl, m, label) for tbl, m, label in measures]
    val_props: Dict[str, Any] = {
        "fontSize": lit("24D"),
        "bold": lit("true"),
        "fontColor": solid("#0F172A"),
    }
    if exact_units:
        val_props["labelDisplayUnits"] = lit("1D")
    return {
        "$schema": SCHEMA_VISUAL,
        "name": det_hex(seed),
        "position": {"x": 24, "y": y, "z": 3000, "width": 1872, "height": 104, "tabOrder": 3000},
        "visual": {
            "visualType": "cardVisual",
            "query": {"queryState": {"Data": {"projections": projs}}},
            "objects": {
                "value": [{"properties": val_props, "selector": {"id": "default"}}],
                "label": [{"properties": {"fontSize": lit("11D"), "fontColor": solid("#475569")}, "selector": {"id": "default"}}],
                "padding": [{"properties": {"paddingUniform": lit("8D")}, "selector": {"id": "default"}}],
                "layout": [{"properties": {"paddingUniform": lit("0D"), "maxTiles": lit("5L")}}],
                "accentBar": [{"properties": {"show": lit("true"), "color": solid(accent_color), "position": lit("'Top'"), "width": lit("3D")}, "selector": {"id": "default"}}],
            },
            "visualContainerObjects": {
                "background": [{"properties": {"show": lit("true"), "color": solid("#FFFFFF")}}],
                "border": [{"properties": {"show": lit("true"), "color": solid("#E2E8F0"), "radius": lit("8D")}}],
                "padding": [{"properties": {"top": lit("8D"), "bottom": lit("8D"), "left": lit("8D"), "right": lit("8D")}}],
                "spacing": [{"properties": {"customizeSpacing": lit("true"), "verticalSpacing": lit("2D")}}],
            },
        },
    }


def sort_by_measure(entity: str, prop: str, desc: bool = True) -> Dict[str, Any]:
    return {
        "sort": [{"field": meas_expr(entity, prop), "direction": "Descending" if desc else "Ascending"}],
        "isDefaultSort": True,
    }


def make_cat_filter_bool(seed: str, entity: str, prop: str, val: bool) -> Dict[str, Any]:
    return {
        "name": f"Filter{det_hex(seed, 24)}",
        "field": col_expr(entity, prop),
        "type": "Categorical",
        "filter": {
            "Version": 2,
            "From": [{"Name": "t", "Entity": entity, "Type": 0}],
            "Where": [{
                "Condition": {
                    "In": {
                        "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "t"}}, "Property": prop}}],
                        "Values": [[{"Literal": {"Value": "true" if val else "false"}}]],
                    }
                }
            }],
        },
        "howCreated": "User",
    }


def make_gt_filter_num(seed: str, entity: str, prop: str, gt_val: str) -> Dict[str, Any]:
    return {
        "name": f"Filter{det_hex(seed, 24)}",
        "field": col_expr(entity, prop),
        "type": "Advanced",
        "filter": {
            "Version": 2,
            "From": [{"Name": "t", "Entity": entity, "Type": 0}],
            "Where": [{
                "Condition": {
                    "Comparison": {
                        "ComparisonKind": 1,
                        "Left": {"Column": {"Expression": {"SourceRef": {"Source": "t"}}, "Property": prop}},
                        "Right": {"Literal": {"Value": gt_val}},
                    }
                }
            }],
        },
        "howCreated": "User",
    }


def make_topn_filter(seed: str, cat_entity: str, cat_prop: str, fact_entity: str, fact_col: str, n: int, agg_func: int = 0) -> Dict[str, Any]:
    return {
        "name": f"Filter{det_hex(seed, 24)}",
        "field": col_expr(cat_entity, cat_prop),
        "type": "TopN",
        "filter": {
            "Version": 2,
            "From": [
                {
                    "Name": "subquery",
                    "Expression": {
                        "Subquery": {
                            "Query": {
                                "Version": 2,
                                "From": [
                                    {"Name": "c", "Entity": cat_entity, "Type": 0},
                                    {"Name": "f", "Entity": fact_entity, "Type": 0},
                                ],
                                "Select": [
                                    {"Column": {"Expression": {"SourceRef": {"Source": "c"}}, "Property": cat_prop}, "Name": "field"}
                                ],
                                "OrderBy": [
                                    {
                                        "Direction": 2,
                                        "Expression": {
                                            "Aggregation": {
                                                "Expression": {"Column": {"Expression": {"SourceRef": {"Source": "f"}}, "Property": fact_col}},
                                                "Function": agg_func,
                                            }
                                        },
                                    }
                                ],
                                "Top": n,
                            }
                        }
                    },
                    "Type": 2,
                },
                {"Name": "c", "Entity": cat_entity, "Type": 0},
            ],
            "Where": [{
                "Condition": {
                    "In": {
                        "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "c"}}, "Property": cat_prop}}],
                        "Table": {"SourceRef": {"Source": "subquery"}},
                    }
                }
            }],
        },
        "howCreated": "User",
    }


def make_visual(
    seed: str,
    vtype: str,
    x: int,
    y: int,
    w: int,
    h: int,
    z: int,
    query_state: Dict[str, Any],
    title: str,
    subtitle: str = "",
    objects: Optional[Dict[str, Any]] = None,
    sort_def: Optional[Dict[str, Any]] = None,
    filters: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    q: Dict[str, Any] = {"queryState": query_state}
    if sort_def:
        q["sortDefinition"] = sort_def
    vis: Dict[str, Any] = {
        "visualType": vtype,
        "query": q,
        "visualContainerObjects": vco_card_style(title, subtitle),
        "drillFilterOtherVisuals": True,
    }
    if objects:
        vis["objects"] = objects
    res: Dict[str, Any] = {
        "$schema": SCHEMA_VISUAL,
        "name": det_hex(seed),
        "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z},
        "visual": vis,
    }
    if filters:
        res["filterConfig"] = {"filters": filters}
    return res


def page_header_visuals(page_key: str, title: str, subtitle: str) -> List[Dict[str, Any]]:
    # Full-width top navigation bar (1872px -> ~234px per tab, zero truncation),
    # then title/subtitle (left) + 3 dropdown slicers (right), zero overlap.
    return [
        make_page_navigator(f"{page_key}_nav", 24, 12, 1872, 36, 1000),
        make_textbox(f"{page_key}_title", 24, 60, 1144, 54, 1500, title, subtitle),
        make_slicer(f"{page_key}_sl_year", 1184, 54, 184, 80, 2000, "Dim_Date", "Year", "Year"),
        make_slicer(f"{page_key}_sl_cat", 1384, 54, 264, 80, 2100, "Dim_Products", "Category Group", "Category Group"),
        make_slicer(f"{page_key}_sl_reg", 1664, 54, 232, 80, 2200, "Dim_Geography", "Region", "Region"),
    ]


def write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")


def build_report() -> None:
    if PAGES_DIR.exists():
        shutil.rmtree(PAGES_DIR)
    PAGES_DIR.mkdir(parents=True, exist_ok=True)
    REG_RES_DIR.mkdir(parents=True, exist_ok=True)

    theme = make_theme()
    write_json(THEME_EXPORT_PATH, theme)
    write_json(REG_RES_DIR / THEME_FILENAME, theme)

    report_json = {
        "$schema": SCHEMA_REPORT,
        "themeCollection": {
            "baseTheme": {
                "name": "Fluent2-CY26SU10",
                "reportVersionAtImport": {"visual": "2.11.0", "report": "3.4.0", "page": "2.3.1"},
                "type": "SharedResources",
            },
            "customTheme": {
                "name": THEME_FILENAME,
                "reportVersionAtImport": {"visual": "2.11.0", "report": "3.4.0", "page": "2.3.1"},
                "type": "RegisteredResources",
            },
        },
        "resourcePackages": [
            {
                "name": "SharedResources",
                "type": "SharedResources",
                "items": [{"name": "Fluent2-CY26SU10", "path": "BaseThemes/Fluent2-CY26SU10.json", "type": "BaseTheme"}],
            },
            {
                "name": "RegisteredResources",
                "type": "RegisteredResources",
                "items": [{"name": THEME_FILENAME, "path": THEME_FILENAME, "type": "CustomTheme"}],
            },
        ],
        "settings": {
            "useStylableVisualContainerHeader": True,
            "exportDataMode": "AllowSummarized",
            "defaultDrillFilterOtherVisuals": True,
            "allowChangeFilterTypes": True,
            "useEnhancedTooltips": True,
            "useDefaultAggregateDisplayName": True,
        },
    }
    write_json(DEF_DIR / "report.json", report_json)

    pages: List[tuple[str, str, List[Dict[str, Any]], Optional[Dict[str, Any]]]] = []

    # ---------------- PAGE 1: EXECUTIVE OVERVIEW ----------------
    p1 = "p1_exec"
    p1_visuals = page_header_visuals(
        p1,
        "Olist E-Commerce Intelligence — Executive Overview",
        "Recognized gross revenue R$ 15.74M across 98,207 orders (2016–2018; canceled/unavailable excluded)",
    ) + [
        make_kpi_strip(f"{p1}_kpi", 142, [
            ("Fact_Order_Items", "Total Revenue", "Total Revenue"),
            ("Fact_Orders", "Total Orders", "Recognized Orders"),
            ("Fact_Orders", "Average Order Value", "Avg Order Value"),
            ("Fact_Orders", "Unique Customers", "Unique Customers"),
            ("Dim_Customers", "Repeat Customer Rate", "Repeat Rate"),
        ]),
        make_visual(
            f"{p1}_trend", "lineClusteredColumnComboChart", 24, 260, 1120, 390, 4000,
            {
                "Category": {"projections": [col_proj("Dim_Date", "Month", "Month")]},
                "Y": {"projections": [meas_proj("Fact_Order_Items", "Total Revenue", "Total Revenue")]},
                "Y2": {"projections": [meas_proj("Fact_Order_Items", "Revenue YoY %", "Revenue YoY %")]},
            },
            "Monthly Revenue & YoY Growth Trajectory",
            "Bars: Recognized Revenue (R$) | Line: YoY % (sparse <R$1K launch months excluded from YoY)",
            objects={
                "dataPoint": [{"properties": {"fill": solid("#1E40AF")}, "selector": {"metadata": "Fact_Order_Items.Total Revenue"}}],
                "legend": [{"properties": {"show": lit("true")}}],
            },
        ),
        make_visual(
            f"{p1}_topcats", "barChart", 1160, 260, 736, 390, 4100,
            {
                "Category": {"projections": [col_proj("Dim_Products", "Category", "Category")]},
                "Y": {"projections": [meas_proj("Fact_Order_Items", "Total Revenue", "Total Revenue")]},
                "Tooltips": {"projections": [meas_proj("Fact_Orders", "Total Orders", "Orders"), meas_proj("Fact_Reviews", "Average Review Score", "Avg Review")]},
            },
            "Top 10 Categories by Revenue",
            "Right-click any category to drill through to Category Detail",
            objects={"dataPoint": [{"properties": {"fill": solid("#1E40AF")}}], "labels": [{"properties": {"show": lit("true")}}]},
            sort_def=sort_by_measure("Fact_Order_Items", "Total Revenue", True),
            filters=[make_topn_filter(f"{p1}_top10cat", "Dim_Products", "Category", "Fact_Order_Items", "total_item_value", 10)],
        ),
        make_visual(
            f"{p1}_regions", "clusteredBarChart", 24, 666, 928, 390, 4200,
            {
                "Category": {"projections": [col_proj("Dim_Geography", "Region", "Macro-Region")]},
                "Y": {"projections": [meas_proj("Fact_Order_Items", "Product Revenue", "Product Revenue"), meas_proj("Fact_Order_Items", "Freight Revenue", "Freight Revenue")]},
            },
            "Product vs Freight Revenue by Brazilian Macro-Region",
            "Southeast leads marketplace GMV; North/Northeast carry higher freight share",
            objects={
                "dataPoint": [
                    {"properties": {"fill": solid("#1E40AF")}, "selector": {"metadata": "Fact_Order_Items.Product Revenue"}},
                    {"properties": {"fill": solid("#D97706")}, "selector": {"metadata": "Fact_Order_Items.Freight Revenue"}},
                ],
                "labels": [{"properties": {"show": lit("true")}}],
            },
            sort_def=sort_by_measure("Fact_Order_Items", "Product Revenue", True),
        ),
        make_visual(
            f"{p1}_status_tbl", "tableEx", 968, 666, 928, 390, 4300,
            {
                "Values": {"projections": [
                    col_proj("Fact_Orders", "Status Group", "Status Group"),
                    col_proj("Fact_Orders", "Order Status", "Order Status"),
                    meas_proj("Fact_Orders", "Total Orders", "Recognized Orders"),
                    meas_proj("Fact_Order_Items", "Total Revenue", "Recognized Revenue"),
                    meas_proj("Fact_Reviews", "Average Review Score", "Avg Review"),
                    meas_proj("Fact_Orders", "On-Time Delivery Rate", "On-Time %"),
                ]}
            },
            "Order Fulfillment & Recognition Breakdown",
            "Canceled and unavailable orders are excluded from recognized revenue & order KPIs",
            sort_def=sort_by_measure("Fact_Order_Items", "Total Revenue", True),
        ),
    ]
    pages.append((det_hex(p1), "Executive Overview", p1_visuals, None))

    # ---------------- PAGE 2: SALES PERFORMANCE ----------------
    p2 = "p2_sales"
    p2_visuals = page_header_visuals(
        p2,
        "Sales Performance & Monetization",
        "2018 covers Jan 1 – Sep 3 (+21.19% vs full-year 2017; +134.93% vs Jan–Sep 2017)",
    ) + [
        make_kpi_strip(f"{p2}_kpi", 142, [
            ("Fact_Order_Items", "Total Revenue", "Total Revenue"),
            ("Fact_Order_Items", "Product Revenue", "Product Revenue"),
            ("Fact_Order_Items", "Freight Revenue", "Freight Revenue"),
            ("Fact_Order_Items", "Freight Share %", "Freight Share %"),
            ("Fact_Order_Items", "2018 vs 2017 YoY %", "2018 vs 2017 YoY %"),
        ]),
        make_visual(
            f"{p2}_yoy", "lineChart", 24, 260, 928, 390, 4000,
            {
                "Category": {"projections": [col_proj("Dim_Date", "Month", "Month")]},
                "Y": {"projections": [meas_proj("Fact_Order_Items", "Total Revenue", "Current Revenue"), meas_proj("Fact_Order_Items", "Revenue Previous Year", "Prior Year Revenue")]},
            },
            "Monthly Revenue vs Prior Year",
            "Tracks YoY expansion from 2017 into 2018 (Nov 2017 Black Friday peak)",
            objects={
                "dataPoint": [
                    {"properties": {"fill": solid("#1E40AF")}, "selector": {"metadata": "Fact_Order_Items.Total Revenue"}},
                    {"properties": {"fill": solid("#94A3B8")}, "selector": {"metadata": "Fact_Order_Items.Revenue Previous Year"}},
                ],
                "legend": [{"properties": {"show": lit("true")}}],
            },
        ),
        make_visual(
            f"{p2}_orders_aov", "lineClusteredColumnComboChart", 968, 260, 928, 390, 4100,
            {
                "Category": {"projections": [col_proj("Dim_Date", "Month", "Month")]},
                "Y": {"projections": [meas_proj("Fact_Orders", "Total Orders", "Recognized Orders")]},
                "Y2": {"projections": [meas_proj("Fact_Orders", "Average Order Value", "Avg Order Value")]},
            },
            "Monthly Orders & Average Order Value (AOV)",
            "Volume growth paired with stable R$ 155–165 order ticket across 2017–2018",
            objects={
                "dataPoint": [{"properties": {"fill": solid("#0D9488")}, "selector": {"metadata": "Fact_Orders.Total Orders"}}],
                "legend": [{"properties": {"show": lit("true")}}],
            },
        ),
        make_visual(
            f"{p2}_qtr_split", "clusteredColumnChart", 24, 666, 928, 390, 4200,
            {
                "Category": {"projections": [col_proj("Dim_Date", "Year Quarter", "Quarter")]},
                "Y": {"projections": [meas_proj("Fact_Order_Items", "Product Revenue", "Product Revenue"), meas_proj("Fact_Order_Items", "Freight Revenue", "Freight Revenue")]},
            },
            "Quarterly Product vs Freight Revenue",
            "Freight consistently represents ~14.3% of total gross order value",
            objects={
                "dataPoint": [
                    {"properties": {"fill": solid("#1E40AF")}, "selector": {"metadata": "Fact_Order_Items.Product Revenue"}},
                    {"properties": {"fill": solid("#D97706")}, "selector": {"metadata": "Fact_Order_Items.Freight Revenue"}},
                ],
            },
        ),
        make_visual(
            f"{p2}_pay_tbl", "clusteredBarChart", 968, 666, 928, 390, 4300,
            {
                "Category": {"projections": [col_proj("Fact_Payments", "Payment Method", "Payment Method")]},
                "Y": {"projections": [meas_proj("Fact_Payments", "Payment Value", "Payment Value")]},
                "Tooltips": {"projections": [meas_proj("Fact_Payments", "Avg Installments", "Avg Installments"), meas_proj("Fact_Orders", "Total Orders", "Orders")]},
            },
            "Payment Method Volume & Installments (Isolated Grain)",
            "Credit cards dominate transaction value with multi-month installment financing",
            objects={"dataPoint": [{"properties": {"fill": solid("#3B82F6")}}], "labels": [{"properties": {"show": lit("true")}}]},
            sort_def=sort_by_measure("Fact_Payments", "Payment Value", True),
        ),
    ]
    pages.append((det_hex(p2), "Sales Performance", p2_visuals, None))

    # ---------------- PAGE 3: CUSTOMER ANALYTICS ----------------
    p3 = "p3_cust"
    p3_visuals = page_header_visuals(
        p3,
        "Customer Analytics & Acquisition",
        "Consolidated on customer_unique_id (94,990 valid buyers across 98,207 orders)",
    ) + [
        make_kpi_strip(f"{p3}_kpi", 142, [
            ("Fact_Orders", "Unique Customers", "Unique Buyers"),
            ("Fact_Orders", "New Customers", "New Customers"),
            ("Fact_Orders", "Returning Customers", "Returning Customers"),
            ("Dim_Customers", "Repeat Customers", "Repeat Buyers (2+)"),
            ("Dim_Customers", "Repeat Customer Rate", "Repeat Rate"),
        ], accent_color="#0D9488", exact_units=True),
        make_visual(
            f"{p3}_new_ret", "clusteredColumnChart", 24, 260, 928, 390, 4000,
            {
                "Category": {"projections": [col_proj("Dim_Date", "Month", "Month")]},
                "Y": {"projections": [meas_proj("Fact_Orders", "New Customers", "New Customers"), meas_proj("Fact_Orders", "Returning Customers", "Returning Customers")]},
            },
            "New vs Returning Customers by Month",
            "Acquisition drives >96% of monthly volume; repeat base grows steadily in 2018",
            objects={
                "dataPoint": [
                    {"properties": {"fill": solid("#1E40AF")}, "selector": {"metadata": "Fact_Orders.New Customers"}},
                    {"properties": {"fill": solid("#0D9488")}, "selector": {"metadata": "Fact_Orders.Returning Customers"}},
                ],
            },
        ),
        make_visual(
            f"{p3}_new_ret_rev", "clusteredColumnChart", 968, 260, 928, 390, 4100,
            {
                "Category": {"projections": [col_proj("Dim_Date", "Year Quarter", "Quarter")]},
                "Y": {"projections": [meas_proj("Fact_Orders", "New Customer Revenue", "New Buyer Revenue"), meas_proj("Fact_Orders", "Returning Customer Revenue", "Returning Buyer Revenue")]},
            },
            "Quarterly Revenue: New vs Returning Buyers",
            "Returning buyer revenue expands as earlier cohorts age",
            objects={
                "dataPoint": [
                    {"properties": {"fill": solid("#3B82F6")}, "selector": {"metadata": "Fact_Orders.New Customer Revenue"}},
                    {"properties": {"fill": solid("#0D9488")}, "selector": {"metadata": "Fact_Orders.Returning Customer Revenue"}},
                ],
            },
        ),
        make_visual(
            f"{p3}_freq", "clusteredBarChart", 24, 666, 928, 390, 4200,
            {
                "Category": {"projections": [col_proj("Dim_Customers", "Purchase Frequency", "Purchase Frequency")]},
                "Y": {"projections": [meas_proj("Fact_Orders", "Unique Customers", "Unique Buyers")]},
            },
            "Customer Purchase Frequency Distribution",
            "92,102 one-time buyers vs 2,652 two-order and 236 three+ order buyers",
            objects={
                "dataPoint": [{"properties": {"fill": solid("#1E40AF")}}],
                "labels": [{"properties": {"show": lit("true"), "labelDisplayUnits": lit("1D")}}],
            },
            sort_def=sort_by_measure("Fact_Orders", "Unique Customers", True),
        ),
        make_visual(
            f"{p3}_val_seg", "clusteredBarChart", 968, 666, 928, 390, 4300,
            {
                "Category": {"projections": [col_proj("Dim_Customers", "Value Segment", "Value Segment")]},
                "Y": {"projections": [meas_proj("Fact_Order_Items", "Total Revenue", "Total Revenue")]},
                "Tooltips": {"projections": [meas_proj("Fact_Orders", "Unique Customers", "Unique Buyers"), meas_proj("Fact_Orders", "Average Order Value", "AOV")]},
            },
            "Revenue Contribution by Customer LTV Segment",
            "High Value (Top 20% LTV >= R$ 209.13) generates over half of marketplace revenue",
            objects={"dataPoint": [{"properties": {"fill": solid("#0D9488")}}], "labels": [{"properties": {"show": lit("true")}}]},
            sort_def=sort_by_measure("Fact_Order_Items", "Total Revenue", True),
        ),
    ]
    pages.append((det_hex(p3), "Customer Analytics", p3_visuals, None))

    # ---------------- PAGE 4: CUSTOMER RETENTION ----------------
    p4 = "p4_ret"
    p4_visuals = page_header_visuals(
        p4,
        "Cohort & Retention Intelligence",
        "First-purchase monthly cohorts (complete observation periods through 2018-08; totals disabled on heatmap)",
    ) + [
        make_kpi_strip(f"{p4}_kpi", 142, [
            ("Fact_Orders", "Unique Customers", "Unique Customers"),
            ("Dim_Customers", "Repeat Customers", "Repeat Buyers"),
            ("Dim_Customers", "Repeat Customer Rate", "Repeat Rate"),
            ("Fact_Cohort_Retention", "Month-1 Retention Rate", "Month-1 Retention"),
            ("Fact_Orders", "Returning Customer Revenue", "Returning Revenue"),
        ], accent_color="#0D9488", exact_units=True),
        make_visual(
            f"{p4}_cohort_mtx", "pivotTable", 24, 260, 1248, 796, 4000,
            {
                "Rows": {"projections": [col_proj("Fact_Cohort_Retention", "Cohort Month", "Cohort Month")]},
                "Columns": {"projections": [col_proj("Fact_Cohort_Retention", "Cohort Age (Months)", "Cohort Age")]},
                "Values": {"projections": [meas_proj("Fact_Cohort_Retention", "Customer Retention Rate", "Retention %")]},
            },
            "Monthly Cohort Retention Matrix (Cohort Month x Months Since First Purchase)",
            "Filtered to complete observation periods (< 2018-09) so partial September data does not distort retention",
            objects={
                "subTotals": [{"properties": {"rowSubtotals": lit("false"), "columnSubtotals": lit("false")}}]
            },
            filters=[make_cat_filter_bool(f"{p4}_complete_flt", "Fact_Cohort_Retention", "is_complete_period", True)],
        ),
        make_visual(
            f"{p4}_ret_curve", "lineChart", 1288, 260, 608, 390, 4100,
            {
                "Category": {"projections": [col_proj("Fact_Cohort_Retention", "Cohort Age (Months)", "Cohort Age")]},
                "Y": {"projections": [meas_proj("Fact_Cohort_Retention", "Customer Retention Rate", "Retention Rate")]},
            },
            "Post-Acquisition Retention Decay (Month 1+)",
            "Month 0 (100%) excluded to highlight Month 1 (0.48%) through Month 18 curve",
            objects={"dataPoint": [{"properties": {"fill": solid("#0D9488")}}]},
            filters=[
                make_cat_filter_bool(f"{p4}_curve_comp", "Fact_Cohort_Retention", "is_complete_period", True),
                make_gt_filter_num(f"{p4}_curve_m1", "Fact_Cohort_Retention", "Cohort Age (Months)", "0D"),
            ],
        ),
        make_visual(
            f"{p4}_reg_ret", "clusteredBarChart", 1288, 666, 608, 390, 4200,
            {
                "Category": {"projections": [col_proj("Dim_Customers", "Region", "Region")]},
                "Y": {"projections": [meas_proj("Dim_Customers", "Repeat Customer Rate", "Repeat Customer Rate")]},
                "Tooltips": {"projections": [meas_proj("Dim_Customers", "Repeat Customers", "Repeat Buyers")]},
            },
            "Repeat Customer Rate by Region",
            "Regional repeat loyalty comparison across valid buyers",
            objects={"dataPoint": [{"properties": {"fill": solid("#1E40AF")}}], "labels": [{"properties": {"show": lit("true")}}]},
            sort_def=sort_by_measure("Dim_Customers", "Repeat Customer Rate", True),
        ),
    ]
    pages.append((det_hex(p4), "Customer Retention", p4_visuals, None))

    # ---------------- PAGE 5: PRODUCT & CATEGORY ANALYSIS ----------------
    p5 = "p5_prod"
    p5_visuals = page_header_visuals(
        p5,
        "Product & Category Portfolio",
        "Category revenue ranking, order velocity, AOV positioning, and customer review quality",
    ) + [
        make_kpi_strip(f"{p5}_kpi", 142, [
            ("Fact_Order_Items", "Total Revenue", "Total Revenue"),
            ("Fact_Orders", "Total Orders", "Total Orders"),
            ("Fact_Orders", "Average Order Value", "Category AOV"),
            ("Fact_Order_Items", "Total Items Sold", "Items Sold"),
            ("Fact_Reviews", "Average Review Score", "Avg Review Score"),
        ]),
        make_visual(
            f"{p5}_cat_rev", "barChart", 24, 260, 928, 390, 4000,
            {
                "Category": {"projections": [col_proj("Dim_Products", "Category", "Category")]},
                "Y": {"projections": [meas_proj("Fact_Order_Items", "Total Revenue", "Total Revenue")]},
                "Tooltips": {"projections": [meas_proj("Fact_Orders", "Total Orders", "Orders"), meas_proj("Fact_Orders", "Average Order Value", "AOV")]},
            },
            "Top 12 Categories by Recognized Revenue",
            "Health & Beauty (#1), Watches & Gifts (#2), Bed Bath Table (#3)",
            objects={"dataPoint": [{"properties": {"fill": solid("#1E40AF")}}], "labels": [{"properties": {"show": lit("true")}}]},
            sort_def=sort_by_measure("Fact_Order_Items", "Total Revenue", True),
            filters=[make_topn_filter(f"{p5}_top12cat", "Dim_Products", "Category", "Fact_Order_Items", "total_item_value", 12)],
        ),
        make_visual(
            f"{p5}_scatter", "scatterChart", 968, 260, 928, 390, 4100,
            {
                "Category": {"projections": [col_proj("Dim_Products", "Category", "Category")]},
                "X": {"projections": [meas_proj("Fact_Orders", "Average Order Value", "Average Order Value")]},
                "Y": {"projections": [meas_proj("Fact_Reviews", "Average Review Score", "Average Review Score")]},
                "Size": {"projections": [meas_proj("Fact_Order_Items", "Total Revenue", "Total Revenue")]},
                "Tooltips": {"projections": [meas_proj("Fact_Orders", "Total Orders", "Orders")]},
            },
            "Category Positioning: AOV vs Review Score (Bubble = Revenue)",
            "Identifies premium high-satisfaction winners vs low-rated volume categories",
            objects={"dataPoint": [{"properties": {"fill": solid("#0D9488")}}]},
            filters=[make_topn_filter(f"{p5}_top25scat", "Dim_Products", "Category", "Fact_Order_Items", "total_item_value", 25)],
        ),
        make_visual(
            f"{p5}_cat_tbl", "tableEx", 24, 666, 1872, 390, 4200,
            {
                "Values": {"projections": [
                    meas_proj("Fact_Order_Items", "Revenue Rank by Category", "Rank"),
                    col_proj("Dim_Products", "Category", "Category"),
                    col_proj("Dim_Products", "Category Group", "Category Group"),
                    meas_proj("Fact_Order_Items", "Total Revenue", "Total Revenue"),
                    meas_proj("Fact_Orders", "Total Orders", "Orders"),
                    meas_proj("Fact_Orders", "Average Order Value", "AOV"),
                    meas_proj("Fact_Reviews", "Average Review Score", "Avg Review"),
                    meas_proj("Fact_Orders", "On-Time Delivery Rate", "On-Time %"),
                ]}
            },
            "Complete Category Scorecard (Right-click any row -> Drillthrough to Category Detail)",
            "Ranked dynamically across all selected categories by Total Revenue",
            sort_def=sort_by_measure("Fact_Order_Items", "Total Revenue", True),
        ),
    ]
    pages.append((det_hex(p5), "Product & Category", p5_visuals, None))

    # ---------------- PAGE 6: CHURN & CUSTOMER RISK ----------------
    p6 = "p6_churn"
    p6_visuals = page_header_visuals(
        p6,
        "Churn Proxy & High-Value Customer Risk",
        "180-day inactivity proxy anchored to max valid order date (2018-09-03) — analytical proxy for win-back targeting",
    ) + [
        make_kpi_strip(f"{p6}_kpi", 142, [
            ("Dim_Customers", "Churned Customer Count", "Churned Proxy (180+d)"),
            ("Dim_Customers", "Revenue at Risk", "Revenue at Risk (180+d)"),
            ("Dim_Customers", "High Value At Risk Count", "High-Value At Risk (90+d)"),
            ("Dim_Customers", "High Value Revenue at Risk", "High-Value Rev at Risk"),
            ("Dim_Customers", "Avg Days Since Last Purchase", "Avg Recency (Days)"),
        ], accent_color="#DC2626"),
        make_visual(
            f"{p6}_tiers", "clusteredBarChart", 24, 260, 928, 360, 4000,
            {
                "Category": {"projections": [col_proj("Dim_Customers", "Risk Tier", "Churn Risk Tier")]},
                "Y": {"projections": [meas_proj("Fact_Orders", "Unique Customers", "Unique Buyers")]},
                "Tooltips": {"projections": [meas_proj("Fact_Order_Items", "Total Revenue", "Historical Revenue")]},
            },
            "Customer Base by Churn Risk Tier (Ref: 2018-09-03)",
            "57,669 customers inactive 180+ days; 22,571 at risk (90–179d); 14,750 active (<90d)",
            objects={"dataPoint": [{"properties": {"fill": solid("#DC2626")}}], "labels": [{"properties": {"show": lit("true")}}]},
            sort_def=sort_by_measure("Fact_Orders", "Unique Customers", True),
        ),
        make_visual(
            f"{p6}_hv_state", "clusteredBarChart", 968, 260, 928, 360, 4100,
            {
                "Category": {"projections": [col_proj("Dim_Customers", "State", "State")]},
                "Y": {"projections": [meas_proj("Dim_Customers", "High Value Revenue at Risk", "High-Value Rev at Risk")]},
                "Tooltips": {"projections": [meas_proj("Dim_Customers", "High Value At Risk Count", "High-Value Buyers at Risk")]},
            },
            "Top 10 States by High-Value Revenue at Risk",
            "Top 20% LTV buyers (>= R$ 209.13) inactive 90+ days",
            objects={"dataPoint": [{"properties": {"fill": solid("#D97706")}}], "labels": [{"properties": {"show": lit("true")}}]},
            sort_def=sort_by_measure("Dim_Customers", "High Value Revenue at Risk", True),
            filters=[make_topn_filter(f"{p6}_top10st", "Dim_Customers", "State", "Dim_Customers", "lifetime_total_revenue", 10)],
        ),
        make_visual(
            f"{p6}_hv_tbl", "tableEx", 24, 636, 1872, 420, 4200,
            {
                "Values": {"projections": [
                    col_proj("Dim_Customers", "Customer ID", "Customer ID"),
                    col_proj("Dim_Customers", "State", "State"),
                    col_proj("Dim_Customers", "City", "City"),
                    col_proj("Dim_Customers", "Risk Tier", "Risk Tier"),
                    col_proj("Dim_Customers", "Last Purchase", "Last Purchase"),
                    meas_proj("Dim_Customers", "Days Inactive", "Days Inactive"),
                    meas_proj("Dim_Customers", "Customer Orders", "Orders"),
                    meas_proj("Dim_Customers", "Customer Lifetime Revenue", "Lifetime Revenue"),
                ]}
            },
            "Prioritized High-Value At-Risk Win-Back List (Top 20% LTV, 90+ Days Inactive)",
            "Filtered to High-Value At-Risk cohort; sorted by highest Customer Lifetime Revenue",
            sort_def=sort_by_measure("Dim_Customers", "Customer Lifetime Revenue", True),
            filters=[make_cat_filter_bool(f"{p6}_hv_only", "Dim_Customers", "is_high_value_at_risk", True)],
        ),
    ]
    pages.append((det_hex(p6), "Churn & Customer Risk", p6_visuals, None))

    # ---------------- PAGE 7: GEOGRAPHICAL ANALYSIS ----------------
    p7 = "p7_geo"
    p7_visuals = page_header_visuals(
        p7,
        "Geographical & Logistics Footprint",
        "State GMV, freight & lead time (Azure Maps blocked by tenant admin region policy; using State Logistics Scatter)",
    ) + [
        make_kpi_strip(f"{p7}_kpi", 142, [
            ("Fact_Order_Items", "Total Revenue", "Total Revenue"),
            ("Fact_Orders", "Total Orders", "Recognized Orders"),
            ("Fact_Order_Items", "Freight Share %", "Freight Share %"),
            ("Fact_Orders", "Average Delivery Days", "Avg Delivery Days"),
            ("Fact_Orders", "On-Time Delivery Rate", "On-Time Rate"),
        ]),
        make_visual(
            f"{p7}_st_scatter", "scatterChart", 24, 260, 848, 796, 4000,
            {
                "Category": {"projections": [col_proj("Dim_Geography", "State Name", "State")]},
                "Series": {"projections": [col_proj("Dim_Geography", "Region", "Macro-Region")]},
                "X": {"projections": [meas_proj("Fact_Orders", "Average Delivery Days", "Avg Delivery Days")]},
                "Y": {"projections": [meas_proj("Fact_Order_Items", "Freight Share %", "Freight Share %")]},
                "Size": {"projections": [meas_proj("Fact_Order_Items", "Total Revenue", "Total Revenue")]},
                "Tooltips": {"projections": [meas_proj("Fact_Orders", "Total Orders", "Orders"), meas_proj("Fact_Orders", "On-Time Delivery Rate", "On-Time %")]},
            },
            "State Logistics Efficiency: Delivery Days vs Freight Share %",
            "Bubble = Revenue | Color = Macro-Region (Southeast achieves fastest & lowest-freight fulfillment)",
            objects={"legend": [{"properties": {"show": lit("true")}}]},
        ),
        make_visual(
            f"{p7}_st_bar", "barChart", 888, 260, 1008, 390, 4100,
            {
                "Category": {"projections": [col_proj("Dim_Geography", "UF", "State")]},
                "Y": {"projections": [meas_proj("Fact_Order_Items", "Total Revenue", "Total Revenue")]},
                "Tooltips": {"projections": [meas_proj("Fact_Orders", "Average Delivery Days", "Avg Delivery Days"), meas_proj("Fact_Order_Items", "Freight Share %", "Freight Share %")]},
            },
            "Top 12 States by Total Revenue",
            "Sao Paulo (SP) alone exceeds 37% of marketplace revenue",
            objects={"dataPoint": [{"properties": {"fill": solid("#1E40AF")}}], "labels": [{"properties": {"show": lit("true")}}]},
            sort_def=sort_by_measure("Fact_Order_Items", "Total Revenue", True),
            filters=[make_topn_filter(f"{p7}_top12st", "Dim_Geography", "UF", "Fact_Order_Items", "total_item_value", 12)],
        ),
        make_visual(
            f"{p7}_st_tbl", "tableEx", 888, 666, 1008, 390, 4200,
            {
                "Values": {"projections": [
                    col_proj("Dim_Geography", "UF", "UF"),
                    col_proj("Dim_Geography", "State Name", "State Name"),
                    col_proj("Dim_Geography", "Region", "Region"),
                    meas_proj("Fact_Order_Items", "Total Revenue", "Revenue"),
                    meas_proj("Fact_Orders", "Total Orders", "Orders"),
                    meas_proj("Fact_Order_Items", "Freight Share %", "Freight %"),
                    meas_proj("Fact_Orders", "Average Delivery Days", "Delivery Days"),
                    meas_proj("Fact_Orders", "On-Time Delivery Rate", "On-Time %"),
                ]}
            },
            "State Logistics & Expansion Scorecard",
            "High-freight / slow-delivery states represent regional fulfillment hub opportunities",
            sort_def=sort_by_measure("Fact_Order_Items", "Total Revenue", True),
        ),
    ]
    pages.append((det_hex(p7), "Geographical Analysis", p7_visuals, None))

    # ---------------- PAGE 8: CUSTOMER EXPERIENCE ----------------
    p8 = "p8_cx"
    p8_visuals = page_header_visuals(
        p8,
        "Customer Experience & Delivery SLA",
        "Review score distribution, delivery delay impact on CSAT, and negative review drivers",
    ) + [
        make_kpi_strip(f"{p8}_kpi", 142, [
            ("Fact_Reviews", "Average Review Score", "Avg Review Score"),
            ("Fact_Reviews", "Negative Review Count", "1-2 Star Reviews"),
            ("Fact_Reviews", "Negative Review Rate", "Negative Rate"),
            ("Fact_Orders", "Average Delivery Days", "Avg Delivery Days"),
            ("Fact_Orders", "On-Time Delivery Rate", "On-Time Delivery %"),
        ], accent_color="#0D9488"),
        make_visual(
            f"{p8}_rev_dist", "clusteredColumnChart", 24, 260, 928, 390, 4000,
            {
                "Category": {"projections": [col_proj("Fact_Reviews", "Review Score", "Review Score")]},
                "Y": {"projections": [meas_proj("Fact_Reviews", "Reviewed Orders", "Reviewed Orders")]},
            },
            "Reviewed Order Volume by Review Score (1–5 Stars)",
            "Strong 5-star majority (~58%), with a polarized 1-star dissatisfaction tail",
            objects={"dataPoint": [{"properties": {"fill": solid("#1E40AF")}}], "labels": [{"properties": {"show": lit("true")}}]},
        ),
        make_visual(
            f"{p8}_delay_rev", "clusteredColumnChart", 968, 260, 928, 390, 4100,
            {
                "Category": {"projections": [col_proj("Fact_Orders", "Delivery SLA Bucket", "Delivery SLA Bucket")]},
                "Y": {"projections": [meas_proj("Fact_Reviews", "Average Review Score", "Avg Review Score")]},
                "Tooltips": {"projections": [meas_proj("Fact_Orders", "Total Orders", "Orders")]},
            },
            "Delivery Delay Bucket vs Average Review Score",
            "On-time orders average 4.29 stars vs 1.70 stars when 8+ days late",
            objects={"dataPoint": [{"properties": {"fill": solid("#DC2626")}}], "labels": [{"properties": {"show": lit("true")}}]},
            sort_def=sort_by_measure("Fact_Reviews", "Average Review Score", True),
        ),
        make_visual(
            f"{p8}_cx_trend", "lineClusteredColumnComboChart", 24, 666, 928, 390, 4200,
            {
                "Category": {"projections": [col_proj("Dim_Date", "Month", "Month")]},
                "Y": {"projections": [meas_proj("Fact_Orders", "On-Time Delivery Rate", "On-Time Rate %")]},
                "Y2": {"projections": [meas_proj("Fact_Reviews", "Average Review Score", "Avg Review Score")]},
            },
            "Monthly On-Time Delivery Rate vs Review Score",
            "Review scores dip sharply during Nov 2017 & Feb–Mar 2018 logistics congestion",
            objects={
                "dataPoint": [{"properties": {"fill": solid("#0D9488")}, "selector": {"metadata": "Fact_Orders.On-Time Delivery Rate"}}],
                "legend": [{"properties": {"show": lit("true")}}],
            },
        ),
        make_visual(
            f"{p8}_cx_tbl", "tableEx", 968, 666, 928, 390, 4300,
            {
                "Values": {"projections": [
                    col_proj("Dim_Products", "Category", "Category"),
                    meas_proj("Fact_Orders", "Total Orders", "Orders"),
                    meas_proj("Fact_Reviews", "Average Review Score", "Avg Review"),
                    meas_proj("Fact_Reviews", "Negative Review Rate", "Negative %"),
                    meas_proj("Fact_Orders", "On-Time Delivery Rate", "On-Time %"),
                ]}
            },
            "Category Customer Experience Scorecard",
            "Sorted by highest Negative Review Rate for quality & fulfillment intervention",
            sort_def=sort_by_measure("Fact_Reviews", "Negative Review Rate", True),
        ),
    ]
    pages.append((det_hex(p8), "Customer Experience", p8_visuals, None))

    # ---------------- HIDDEN DRILLTHROUGH PAGE: CATEGORY DETAIL ----------------
    p9 = "p9_dt_cat"
    dt_filter_id = f"Filter{det_hex('dt_cat_flt', 24)}"
    p9_visuals = [
        make_back_button(f"{p9}_back", 24, 16, 120, 44, 1000),
        make_textbox(
            f"{p9}_title", 160, 16, 1736, 52, 1100,
            "Category Deep-Dive (Drillthrough)",
            "Filtered by selected product category from Executive Overview or Product & Category pages",
        ),
        make_kpi_strip(f"{p9}_kpi", 88, [
            ("Fact_Order_Items", "Total Revenue", "Category Revenue"),
            ("Fact_Orders", "Total Orders", "Category Orders"),
            ("Fact_Orders", "Average Order Value", "Category AOV"),
            ("Fact_Reviews", "Average Review Score", "Avg Review Score"),
            ("Fact_Orders", "On-Time Delivery Rate", "On-Time Delivery %"),
        ]),
        make_visual(
            f"{p9}_trend", "lineChart", 24, 212, 928, 400, 4000,
            {
                "Category": {"projections": [col_proj("Dim_Date", "Month", "Month")]},
                "Y": {"projections": [meas_proj("Fact_Order_Items", "Total Revenue", "Total Revenue")]},
            },
            "Category Monthly Revenue Trend",
            "Recognized sales trajectory for selected category",
            objects={"dataPoint": [{"properties": {"fill": solid("#1E40AF")}}]},
        ),
        make_visual(
            f"{p9}_states", "barChart", 968, 212, 928, 400, 4100,
            {
                "Category": {"projections": [col_proj("Dim_Geography", "UF", "State")]},
                "Y": {"projections": [meas_proj("Fact_Order_Items", "Total Revenue", "Total Revenue")]},
            },
            "Top 10 States for Selected Category",
            "Regional demand concentration",
            objects={"dataPoint": [{"properties": {"fill": solid("#0D9488")}}], "labels": [{"properties": {"show": lit("true")}}]},
            sort_def=sort_by_measure("Fact_Order_Items", "Total Revenue", True),
            filters=[make_topn_filter(f"{p9}_top10st", "Dim_Geography", "UF", "Fact_Order_Items", "total_item_value", 10)],
        ),
        make_visual(
            f"{p9}_sellers", "tableEx", 24, 628, 1872, 428, 4200,
            {
                "Values": {"projections": [
                    col_proj("Dim_Sellers", "Seller ID", "Seller ID"),
                    col_proj("Dim_Sellers", "Seller State", "Seller State"),
                    col_proj("Dim_Sellers", "Seller City", "Seller City"),
                    meas_proj("Fact_Order_Items", "Total Revenue", "Revenue"),
                    meas_proj("Fact_Orders", "Total Orders", "Orders"),
                    meas_proj("Fact_Reviews", "Average Review Score", "Avg Review"),
                    meas_proj("Fact_Orders", "On-Time Delivery Rate", "On-Time %"),
                ]}
            },
            "Top Sellers in Selected Category",
            "Seller performance breakdown",
            sort_def=sort_by_measure("Fact_Order_Items", "Total Revenue", True),
        ),
    ]
    p9_extra = {
        "visibility": "HiddenInViewMode",
        "filterConfig": {
            "filters": [{
                "name": dt_filter_id,
                "field": col_expr("Dim_Products", "Category"),
                "type": "Categorical",
                "howCreated": "Drillthrough",
            }]
        },
        "pageBinding": {
            "name": "Pod",
            "type": "Drillthrough",
            "parameters": [{
                "name": f"Param_{dt_filter_id}",
                "boundFilter": dt_filter_id,
                "fieldExpr": col_expr("Dim_Products", "Category"),
            }],
        },
    }
    pages.append((det_hex(p9), "Category Detail", p9_visuals, p9_extra))

    page_order = [pid for pid, _, _, _ in pages]
    write_json(PAGES_DIR / "pages.json", {
        "$schema": SCHEMA_PAGES,
        "pageOrder": page_order,
        "activePageName": page_order[0],
    })

    total_visuals = 0
    for pid, dname, visuals, extra in pages:
        pdir = PAGES_DIR / pid
        pobj: Dict[str, Any] = {
            "$schema": SCHEMA_PAGE,
            "name": pid,
            "displayName": dname,
            "displayOption": "FitToPage",
            "height": 1080,
            "width": 1920,
            "objects": {
                "background": [{"properties": {"color": solid("#F8FAFC"), "transparency": lit("0D")}}],
                "outspace": [{"properties": {"color": solid("#F1F5F9")}}],
            },
        }
        if extra:
            pobj.update(extra)
        write_json(pdir / "page.json", pobj)
        for v in visuals:
            write_json(pdir / "visuals" / v["name"] / "visual.json", v)
            total_visuals += 1

    print(f"Generated {len(pages)} PBIR pages ({total_visuals} visuals) at {REPORT_DIR}")


if __name__ == "__main__":
    build_report()
