import pypdf

def check_pdf():
    pdf_path = "uploads/022a8f08-df2f-4e13-9fcf-def701000a14_67601078382e3cb6418f95eed1adc3a7.pdf"
    try:
        reader = pypdf.PdfReader(pdf_path)
        print("Total pages:", len(reader.pages))
        text = reader.pages[0].extract_text()
        print("--- Page 1 Snippet ---")
        print(text[:1000])
    except Exception as e:
        print("Error:", e)

if __name__ == "__main__":
    check_pdf()
