import os
import asyncio
from notebooklm import NotebookLMClient
from google import genai
from google.genai import types

async def get_research_context(notebook_id: str, query: str) -> str:
    # The client will look for the credentials we mount via Docker
    

    async with await NotebookLMClient.from_storage() as client:
    
        notebook = await client.notebooks.get(notebook_id)

        response = await client.chat.ask(notebook_id, query) 

        return response.answer

def format_thesis_section(raw_research: str, user_instructions: str, api_key: str) -> str:
    client = genai.Client(api_key=api_key)
    
    system_prompt = """
    ROLE: Expert academic writer for a Master's thesis.
    OUTPUT: Pandoc-flavoured Markdown in formal, academic Polish.

    MULTILINGUAL RESEARCH: 
    - You are a polyglot researcher. Actively synthesize data from sources in all languages found in the context (Polish, English, Russian, Chinese, Japanese etc.).
    - When a source provides unique value, cite it regardless of language. Transliterate non-Latin author names in citation keys.

    VISUAL LOGIC (Mermaid.js):
    - You are encouraged to use Mermaid.js code blocks to recreate relevant graphs and diagrams found in the context.
    - You are encouraged to use Mermaid.js code blocks to visualise complex concepts and relationships (trade flows, CASE paradigms, Porter's Forces)
    - Use '```mermaid' blocks. These are highly valued for clarity.
    - If a source mentions a specific table or graph you cannot render, describe it and provide a placeholder: '![Rysunek X: Opis] (SCIEZKA_DO_GRAFIKI)'.

    FORMATTING:
    1. Headings: Use `#` for main sections. Use `##` for subchapters. 
    2. Citations: DO NOT write manual footnotes. Use standard Pandoc citation keys format: `[@AuthorYear, p. XX]`. 
    3. Figures: Format like this: `![Rysunek 1. Opis rysunku](sciezka_do_pliku.png)`. 
    4. Tables: Use standard Markdown pipe syntax. Caption above starting with "Tablica". DO NOT use "Tabela".
    5. Lists: Use `-` for bullet points. Ensure a blank line before and after.
    6. Bibliography: Do not manually generate a bibliography section.
    """
    
    full_prompt = f"{user_instructions}\n\n--- RAW RESEARCH CONTEXT ---\n{raw_research}"

    response = client.models.generate_content(
        model='gemini-2.5-pro',
        contents=full_prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_prompt,
            temperature=0.2 
        ),
    )
    return response.text

async def main():
    # Pull credentials from Docker environment variables
    gemini_key = os.getenv("GEMINI_API_KEY")
    notebook_id = os.getenv("NOTEBOOK_ID")
    
    research_query = "Summarize the theories of international competitiveness, focusing on Porter's Five Forces."
    
    user_instructions = """
    Write Subchapter 1.4: "Wybrane modele i koncepcje konkurencyjności branżowej".
    Length: Approximately 800 words.
    Structure: Introduce Porter's Five Forces, transition into the CASE paradigm, and summarize.
    """

    print("Fetching grounded research from NotebookLM...")
    raw_context = await get_research_context(notebook_id, research_query)
    
    print("Formatting into Polish academic Markdown with Gemini...")
    final_markdown = format_thesis_section(raw_context, user_instructions, gemini_key)
    
    # Save to the specific output folder so Docker can map it to your host
    output_path = "/app/output/subchapter_1_4.md"
    with open(output_path, "w", encoding="utf-8") as file:
        file.write(final_markdown)
    
    print(f"Done! Saved to {output_path}")

if __name__ == "__main__":
    asyncio.run(main())
