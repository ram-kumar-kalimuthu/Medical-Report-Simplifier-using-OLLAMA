from langchain_ollama import ChatOllama

# Connect to your local model
llm = ChatOllama(model="llama3.2:3b", temperature=0)

response = llm.invoke("Explain 'Bilateral Pulmonary Opacities' to a 10-year old.")
print(response.content)