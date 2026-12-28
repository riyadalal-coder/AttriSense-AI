import csv
import io
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.ml.predictor import predictor
from app.models.models import Prediction, User
from app.routers.dashboard import get_department_analysis, get_dashboard_summary
from app.services.audit_service import log_action
from database import get_db

router = APIRouter(prefix="/api/reports", tags=["Reports"])


@router.get("/summary")
def get_report_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    summary = get_dashboard_summary(current_user, db)
    departments = get_department_analysis(current_user, db)
    model_metrics = {}
    try:
        model_metrics = predictor.get_metrics().get("stacking_metrics", {})
    except Exception:
        pass

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "overview": {
            "total_employees": summary["total_employees"],
            "total_assessed": summary["total_assessed"],
            "predicted_leave": summary["predicted_leave"],
            "predicted_stay": summary["predicted_stay"],
            "attrition_rate": summary["attrition_rate"],
            "retention_rate": summary["retention_rate"],
            "risk_distribution": summary["risk_distribution"],
        },
        "departments": departments,
        "model_performance": model_metrics,
        "recommendations": summary["recommendations"],
    }


@router.get("/export")
def export_report(
    format: str = Query(default="csv", pattern="^(csv|pdf)$"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if format == "csv":
        preds = db.query(Prediction).order_by(Prediction.created_at.desc()).all()
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(
            [
                "Prediction ID",
                "Employee Code",
                "Employee Name",
                "Department",
                "Predicted Result",
                "Attrition Probability (%)",
                "Risk Category",
                "Model Version",
                "Prediction Date",
            ]
        )
        for p in preds:
            writer.writerow(
                [
                    p.id,
                    p.employee_code_snapshot or "",
                    p.employee_name_snapshot or "",
                    p.department_snapshot or "",
                    p.predicted_class,
                    round(p.attrition_probability * 100, 2),
                    p.risk_category,
                    p.model_version,
                    p.created_at.isoformat() if p.created_at else "",
                ]
            )
        output.seek(0)
        log_action(db, current_user.id, "Exported attrition prediction CSV report")
        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=attrisense_predictions_report.csv"},
        )

    report_data = get_report_summary(current_user, db)
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, title="AttriSense AI Executive HR Report")
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph("AttriSense AI - Employee Attrition & Retention Report", styles["Title"]))
    elements.append(
        Paragraph(
            f"Generated on {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} | Decision Support Summary",
            styles["Normal"],
        )
    )
    elements.append(Spacer(1, 14))

    ov = report_data["overview"]
    elements.append(Paragraph("1. Workforce Attrition Overview", styles["Heading2"]))
    ov_table = Table(
        [
            ["Metric", "Value"],
            ["Total Employees in Directory", str(ov["total_employees"])],
            ["Employees Assessed", str(ov["total_assessed"])],
            ["Predicted to Stay", str(ov["predicted_stay"])],
            ["Predicted to Leave", str(ov["predicted_leave"])],
            ["Predicted Attrition Rate", f"{ov['attrition_rate']}%"],
            ["High / Medium / Low Risk", f"{ov['risk_distribution']['High']} / {ov['risk_distribution']['Medium']} / {ov['risk_distribution']['Low']}"],
        ],
        colWidths=[260, 220],
    )
    ov_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F2942")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(ov_table)
    elements.append(Spacer(1, 14))

    elements.append(Paragraph("2. Department-Wise Analysis", styles["Heading2"]))
    dept_rows = [["Department", "Employees", "Predicted Leave", "High Risk", "Attrition Rate"]]
    for d in report_data["departments"]:
        dept_rows.append(
            [
                d["department"],
                str(d["employee_count"]),
                str(d["predicted_leave"]),
                str(d["high_risk"]),
                f"{d['attrition_rate']}%",
            ]
        )
    dept_table = Table(dept_rows, colWidths=[180, 75, 90, 70, 85])
    dept_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F2942")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(dept_table)
    elements.append(Spacer(1, 14))

    mp = report_data.get("model_performance", {})
    if mp:
        elements.append(Paragraph("3. Stacking Classifier Performance (Test Split)", styles["Heading2"]))
        elements.append(
            Paragraph(
                f"Accuracy: {round(mp.get('accuracy', 0)*100, 2)}% | "
                f"Precision: {round(mp.get('precision', 0)*100, 2)}% | "
                f"Recall: {round(mp.get('recall', 0)*100, 2)}% | "
                f"F1-Score: {round(mp.get('f1_score', 0)*100, 2)}% | "
                f"ROC-AUC: {round(mp.get('roc_auc', 0)*100, 2)}%",
                styles["Normal"],
            )
        )
        elements.append(Spacer(1, 10))

    elements.append(
        Paragraph(
            "Disclaimer: Predictions are statistical estimates intended solely as HR decision-support insights and must not be used for automated employment decisions.",
            styles["Italic"],
        )
    )

    doc.build(elements)
    buffer.seek(0)
    log_action(db, current_user.id, "Generated executive PDF attrition report")
    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=attrisense_executive_report.pdf"},
    )
