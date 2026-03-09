import os, json
from openai import OpenAI
from neo4j import GraphDatabase
from dotenv import load_dotenv
from classifier import classify_interaction

load_dotenv()
client = OpenAI()

NEO4J_URI = os.getenv("NEO4J_URI")
NEO4J_USERNAME = os.getenv("NEO4J_USERNAME")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")

def get_embedding(text):
    return client.embeddings.create(input=text, model="text-embedding-3-small").data[0].embedding

def run_graph_orchestrator():
    print("🤖 Starting Neo4j Incident Clustering Orchestrator...")
    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USERNAME, NEO4J_PASSWORD))
    
    try:
        with driver.session() as session:
            new_emails = session.run("MATCH (e:Email) WHERE e.status = 'NEW' RETURN elementId(e) AS id, e.subject AS subject, e.body AS body").data()
            
            if not new_emails:
                print("📭 No 'NEW' emails to triage.")
                return

            for email in new_emails:
                print(f"\nProcessing Email: {email['subject']}...")
                text_input = f"Subject: {email['subject']}\nBody: {email['body']}"
                query_vec = get_embedding(text_input)
                
                # Parallel Search A: Playbooks
                pb_search = session.run("""
                    CALL db.index.vector.queryNodes('playbook_embeddings', 1, $vec) YIELD node AS pb, score
                    RETURN pb.title AS title, pb.content AS content, pb.link AS link, score
                """, vec=query_vec).data()
                
                pb_text = f"Title: {pb_search[0]['title']}\nContent: {pb_search[0]['content']}" if pb_search else "None found."
                
                # Parallel Search B: SOPs
                sop_search = session.run("""
                    CALL db.index.vector.queryNodes('sop_embeddings', 1, $vec) YIELD node AS sop, score
                    RETURN sop.ticket_id AS id, sop.resolution AS res, sop.link AS link, score
                """, vec=query_vec).data()
                
                sop_text = f"Ticket: {sop_search[0]['id']}\nResolution: {sop_search[0]['res']}" if sop_search else "None found."

                # Synthesize
                ai_result = classify_interaction(text_input, pb_text, sop_text)
                if not ai_result: continue
                
                is_legit = ai_result.get("is_legitimate", False)
                status = 'PENDING_REVIEW' if is_legit else 'REJECTED'
                error_code = ai_result.get('extracted_error', 'None')
                system_name = ai_result.get('extracted_system', 'None')
                
                print(f"  -> Extracted: System [{system_name}], Error [{error_code}]")

                # Update Graph and Draw Clusters
                session.run("""
                    MATCH (e:Email) WHERE elementId(e) = $e_id
                    SET e.status = $status, e.ai_analysis = $analysis
                    
                    MERGE (c:Category {name: $cat_name})
                    MERGE (e)-[:CATEGORIZED_AS]->(c)
                    
                    // Conditionally draw System and Error clusters
                    FOREACH (ignore IN CASE WHEN $sys <> 'None' THEN [1] ELSE [] END |
                        MERGE (sysNode:System {name: $sys})
                        MERGE (e)-[:AFFECTS_SYSTEM]->(sysNode)
                    )
                    FOREACH (ignore IN CASE WHEN $err <> 'None' THEN [1] ELSE [] END |
                        MERGE (errNode:Error {code: $err})
                        MERGE (e)-[:THROWS_ERROR]->(errNode)
                    )
                """, e_id=email['id'], status=status, analysis=json.dumps(ai_result), cat_name=ai_result.get('category', 'None'), sys=system_name, err=error_code)

        print("\n✅ Graph Orchestrator run complete. Incidents Clustered.")
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        driver.close()

if __name__ == "__main__":
    run_graph_orchestrator()