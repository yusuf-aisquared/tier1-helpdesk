import os, json
from openai import OpenAI
from neo4j import GraphDatabase
from dotenv import load_dotenv

load_dotenv()
client = OpenAI()

NEO4J_URI = os.getenv("NEO4J_URI")
NEO4J_USERNAME = os.getenv("NEO4J_USERNAME")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")

def get_embedding(text):
    return client.embeddings.create(input=text, model="text-embedding-3-small").data[0].embedding

def setup_graph():
    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USERNAME, NEO4J_PASSWORD))
    
    with driver.session() as session:
        print("📦 Setting up Graph Constraints & Vector Indexes...")
        session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (e:Error) REQUIRE e.code IS UNIQUE;")
        session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (s:System) REQUIRE s.name IS UNIQUE;")
        session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (sop:SOP) REQUIRE sop.ticket_id IS UNIQUE;")
        session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (p:Playbook) REQUIRE p.title IS UNIQUE;")
        
        session.run("""
            CREATE VECTOR INDEX sop_embeddings IF NOT EXISTS FOR (s:SOP) ON (s.embedding)
            OPTIONS {indexConfig: {`vector.dimensions`: 1536, `vector.similarity_function`: 'cosine'}}
        """)
        session.run("""
            CREATE VECTOR INDEX playbook_embeddings IF NOT EXISTS FOR (p:Playbook) ON (p.embedding)
            OPTIONS {indexConfig: {`vector.dimensions`: 1536, `vector.similarity_function`: 'cosine'}}
        """)

        data_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../data"))
        
        # Load Playbooks
        with open(os.path.join(data_dir, "playbooks.json"), "r") as f: playbooks = json.load(f)
        print("🧠 Embedding Playbooks into Neo4j...")
        for pb in playbooks:
            session.run("""
                MERGE (p:Playbook {title: $title})
                SET p.content = $content, p.link = $link, p.embedding = $vec
            """, title=pb['title'], content=pb['content'], link=pb['link'], vec=get_embedding(pb['content']))

        # Load SOPs (Historical Tickets)
        with open(os.path.join(data_dir, "kb_tickets.json"), "r") as f: tickets = json.load(f)
        print("🧠 Embedding Historical Tickets into Neo4j...")
        for tk in tickets:
            session.run("""
                MERGE (sop:SOP {ticket_id: $t_id})
                SET sop.category = $cat, sop.description = $desc, sop.resolution = $res, sop.link = $link, sop.embedding = $vec
            """, t_id=tk['ticket_id'], cat=tk['category'], desc=tk['problem_description'], res=tk['resolution_steps'], link=tk['sop_link'], vec=get_embedding(tk['problem_description']))

    driver.close()
    print("✅ Neo4j Multi-Source Setup Complete!")

if __name__ == "__main__":
    setup_graph()