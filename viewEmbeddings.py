import sqlite3
import struct

# Connect to the Chroma SQLite database
conn = sqlite3.connect(r'c:\My Stuff\My Projects\HRMS_Chatbot\chroma_db\chroma.sqlite3')
cursor = conn.cursor()

# Query embeddings_queue for ID, binary vector, and encoding
cursor.execute('''
    SELECT id, vector, encoding 
    FROM embeddings_queue 
    WHERE vector IS NOT NULL 
    LIMIT 1
''')

row = cursor.fetchone()
if row:
    doc_id, vector_blob, encoding = row
    
    # Unpack binary blob into float array (4 bytes per float32)
    dim = len(vector_blob) // 4
    vector_floats = list(struct.unpack(f'{dim}f', vector_blob))
    
    print(f"Document ID: {doc_id}")
    print(f"Encoding: {encoding}")
    print(f"Vector Dimensions: {len(vector_floats)}")
    print(f"Vector values: {vector_floats}")

conn.close()
