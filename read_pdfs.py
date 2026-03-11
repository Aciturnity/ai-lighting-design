import fitz
import os

pdf_dir = r'c:\Users\lml\Desktop\项目汇总\AI内容生成平台\ai_note_generate-master (1)\ai_note_generate-master\参考文献'
for f in os.listdir(pdf_dir):
    if f.endswith('.pdf') and '体检' not in f:
        try:
            doc = fitz.open(os.path.join(pdf_dir, f))
            text = ''
            for page in doc[:3]:
                text += page.get_text()
            print(f'=== {f} ===')
            print(text[:3000])
            print('\n' + '='*50 + '\n')
        except Exception as e:
            print(f'Error reading {f}: {e}')
