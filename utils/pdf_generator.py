# utils/pdf_generator.py
"""
Utility untuk generate sample PDF document
"""
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from datetime import datetime

def generate_sample_pdf(output_path: str = "sample_document.pdf"):
    """
    Generate sample PDF document untuk testing
    
    Args:
        output_path: Path output file
    """
    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        rightMargin=2*cm,
        leftMargin=2*cm,
        topMargin=2*cm,
        bottomMargin=2*cm
    )
    
    # Container untuk content
    story = []
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#1a1a1a'),
        spaceAfter=30,
        alignment=1  # Center
    )
    
    # Title
    title = Paragraph("SURAT PERSETUJUAN PROYEK", title_style)
    story.append(title)
    story.append(Spacer(1, 0.5*cm))
    
    # Document info
    doc_info = [
        ["Nomor Dokumen:", "SPP/2024/XII/001"],
        ["Tanggal:", datetime.now().strftime("%d %B %Y")],
        ["Hal:", "Persetujuan Proyek Secure Data Sharing"],
    ]
    
    info_table = Table(doc_info, colWidths=[4*cm, 10*cm])
    info_table.setStyle(TableStyle([
        ('FONT', (0, 0), (-1, -1), 'Helvetica', 10),
        ('FONT', (0, 0), (0, -1), 'Helvetica-Bold', 10),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))
    
    story.append(info_table)
    story.append(Spacer(1, 1*cm))
    
    # Content
    content_text = """
    Dengan ini menyatakan bahwa proyek <b>Secure Data Sharing System</b> 
    yang dikembangkan oleh Tim Pengembang telah memenuhi seluruh spesifikasi 
    teknis yang ditetapkan, termasuk:
    """
    story.append(Paragraph(content_text, styles['Normal']))
    story.append(Spacer(1, 0.5*cm))
    
    # List of features
    features = [
        "1. Implementasi enkripsi hybrid (RSA-2048 + AES-256)",
        "2. Digital signature menggunakan standar PKCS#7",
        "3. Key management system yang aman",
        "4. Certificate management (X.509)",
        "5. PDF signing dan verification",
        "6. RESTful API dengan FastAPI",
        "7. Database MongoDB untuk penyimpanan data",
        "8. Dokumentasi lengkap sistem"
    ]
    
    for feature in features:
        story.append(Paragraph(feature, styles['Normal']))
        story.append(Spacer(1, 0.2*cm))
    
    story.append(Spacer(1, 0.5*cm))
    
    conclusion = """
    Dengan demikian, proyek ini <b>DISETUJUI</b> untuk dilanjutkan ke tahap 
    deployment dan implementasi di lingkungan produksi.
    """
    story.append(Paragraph(conclusion, styles['Normal']))
    story.append(Spacer(1, 2*cm))
    
    # Signature section
    signature_data = [
        ["", "", "Surabaya, " + datetime.now().strftime("%d %B %Y")],
        ["", "", ""],
        ["Menyetujui,", "", "Mengetahui,"],
        ["", "", ""],
        ["", "", ""],
        ["", "", ""],
        ["_________________", "", "_________________"],
        ["Project Manager", "", "Technical Lead"],
    ]
    
    sig_table = Table(signature_data, colWidths=[6*cm, 2*cm, 6*cm])
    sig_table.setStyle(TableStyle([
        ('FONT', (0, 0), (-1, -1), 'Helvetica', 10),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    
    story.append(sig_table)
    
    # Build PDF
    doc.build(story)
    print(f"Sample PDF generated: {output_path}")

if __name__ == "__main__":
    generate_sample_pdf()