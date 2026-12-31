from langchain_docling.loader import DoclingLoader
from langchain_docling.loader import ExportType
 
pdf_path = r"D:\agentic ai\day8\fake-resumes\resume-005.pdf"
loader = DoclingLoader(pdf_path, export_type=ExportType.MARKDOWN) # default export=DOC_CHUNCKS
docs = loader.load()
print("number of docs:", len(docs))

for doc in docs:
    print(doc, "\n\n")