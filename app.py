import streamlit as st
from PyPDF2 import PdfReader
import google.generativeai as genai
import os
from dotenv import load_dotenv

# 1. SETUP: Securely load the API key
load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
genai.configure(api_key=GEMINI_API_KEY)

model = genai.GenerativeModel('gemini-2.5-flash')

# --- NEW: Initialize Memory ---
# This allows the app to remember past questions so it doesn't repeat them
if "past_questions" not in st.session_state:
    st.session_state.past_questions = ""
if "current_files" not in st.session_state:
    st.session_state.current_files = []

def main():
    st.set_page_config(page_title="AI Exam Generator", page_icon="📝")
    st.header("Mock Examiner: Predict Your Exam Questions 📝")
    st.write("Upload your study materials to generate unique exam questions.")

    # Upload section
    pdf_docs = st.file_uploader("Upload your PDFs", accept_multiple_files=True)

    if pdf_docs:
        # --- NEW: Reset memory if the user uploads DIFFERENT files ---
        file_names = [pdf.name for pdf in pdf_docs]
        if file_names != st.session_state.current_files:
            st.session_state.current_files = file_names
            st.session_state.past_questions = "" # Wipe memory for new books!
            
        st.success("Documents loaded successfully!")
        
        # Exam Settings
        st.subheader("Exam Settings")
        col1, col2 = st.columns(2)
        
        with col1:
            q_type = st.selectbox("Question Type", ["Multiple Choice (MCQs)", "Short Answer Questions", "Detailed Essay Questions"])
        with col2:
            # --- NEW: Slider increased to 100 ---
            num_questions = st.slider("Number of Questions", min_value=5, max_value=100, value=10)

        # Generate Button
        if st.button("Generate Exam Paper"):
            with st.spinner(f"The AI is analyzing the text and setting {num_questions} questions (This might take a minute)..."):
                
                # Extract text
                raw_text = ""
                for pdf in pdf_docs:
                    try:
                        pdf_reader = PdfReader(pdf)
                        for page in pdf_reader.pages:
                            try:
                                extracted = page.extract_text()
                                if extracted:
                                    raw_text += extracted + "\n"
                            except Exception:
                                pass 
                    except Exception:
                        st.error(f"Could not read {pdf.name}.")
                        return
                
                if not raw_text.strip():
                    st.error("No text could be extracted! Please try a text-based PDF.")
                    return

                # --- NEW: Updated Prompt with Memory ---
                prompt = f"""
                You are an expert exam setter. Read the study material below. 
                Generate {num_questions} {q_type} that are highly likely to appear in an exam.
                
                CRITICAL INSTRUCTION FOR NO REPEATS:
                Below is a list of questions you have ALREADY asked the student. 
                You must generate entirely NEW questions that do not overlap with the previous ones. 
                If, and ONLY if, you have completely exhausted every single fact in the document and cannot make new questions, you may begin repeating the most important concepts.

                PREVIOUSLY ASKED QUESTIONS (DO NOT REPEAT):
                {st.session_state.past_questions}
                
                Guidelines:
                - For MCQs, provide 4 options and an Answer Key at the bottom.
                - For Short/Detailed questions, provide brief "Expected Answer Points".
                - Focus on important concepts.
                
                STUDY MATERIAL:
                {raw_text[:80000]} 
                """
                
                try:
                    # Get response
                    response = model.generate_content(prompt)
                    exam_content = response.text
                    
                    # --- NEW: Save these new questions to the AI's memory ---
                    st.session_state.past_questions += f"\n{exam_content}\n"
                    
                    # Display the generated exam
                    st.divider()
                    st.subheader("Your Generated Exam Paper:")
                    st.write(exam_content)

                    # Download button
                    st.download_button(
                        label="📥 Download Exam Paper",
                        data=exam_content,
                        file_name="AI_Mock_Exam.txt",
                        mime="text/plain"
                    )

                except Exception as e:
                    st.error(f"An error occurred: {e}")

if __name__ == '__main__':
    main()