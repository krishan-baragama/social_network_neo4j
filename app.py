from neo4j import GraphDatabase

# ======================
# Database Access Layer
# ======================
class Database:
    def __init__(self):
        URI = "neo4j+s://034037d6.databases.neo4j.io"
        USERNAME = "neo4j"
        PASSWORD = "z5SPHfmtUfCOXLTFnY2qy0tvZWJAX2MvLGIVYgG-v8M"
        self.driver = GraphDatabase.driver(URI, auth=(USERNAME, PASSWORD))
        self._init_db()

    def _init_db(self):
        with self.driver.session() as session:
            session.run("CREATE CONSTRAINT unique_user_id IF NOT EXISTS FOR (u:User) REQUIRE u.id IS UNIQUE")
            session.run("CREATE CONSTRAINT unique_username IF NOT EXISTS FOR (u:User) REQUIRE u.username IS UNIQUE")

    def close(self):
        self.driver.close()

    # User operations
    def create_user(self, username: str, name: str) -> int:
        with self.driver.session() as session:
            result = session.run(
                "CREATE (u:User {username: $username, name: $name}) RETURN elementId(u) AS id",
                username=username, name=name
            )
            return result.single()["id"]

    def get_user(self, user_id) -> Optional[dict]:
        with self.driver.session() as session:
            result = session.run(
                "MATCH (u:User) WHERE elementId(u) = $id RETURN u, elementId(u) AS id",
                id=user_id
            )
            record = result.single()
            if not record:
                return None
            u = dict(record["u"])
            u["id"] = record["id"]
            return u

    def get_all_users(self) -> List[dict]:
        with self.driver.session() as session:
            result = session.run("MATCH (u:User) RETURN u, elementId(u) AS id")
            users = []
            for record in result:
                u = dict(record["u"])
                u["id"] = record["id"]
                users.append(u)
            return users

    # Post operations
    def create_post(self, user_id, content: str) -> int:
        with self.driver.session() as session:
            result = session.run("""
                MATCH (u:User) WHERE elementId(u) = $user_id
                CREATE (p:Post {content: $content, timestamp: datetime()})
                CREATE (u)-[:POSTED]->(p)
                RETURN elementId(p) AS id
            """, user_id=user_id, content=content)
            return result.single()["id"]

    def get_posts_by_user(self, user_id) -> List[dict]:
        with self.driver.session() as session:
            result = session.run("""
                MATCH (u:User)-[:POSTED]->(p:Post)
                WHERE elementId(u) = $user_id
                RETURN elementId(p) AS id, p.content AS content, 
                       p.timestamp AS timestamp, u.username AS username, u.name AS name
                ORDER BY p.timestamp DESC
            """, user_id=user_id)
            return [{
                'id': record["id"],
                'content': record["content"],
                'timestamp': str(record["timestamp"]),
                'username': record["username"],
                'name': record["name"]
            } for record in result]

    def get_feed(self, user_id) -> List[dict]:
        with self.driver.session() as session:
            result = session.run("""
                MATCH (me:User)-[:FOLLOWS]->(friend:User)-[:POSTED]->(p:Post)
                WHERE elementId(me) = $user_id
                RETURN elementId(p) AS id, p.content AS content,
                       p.timestamp AS timestamp, friend.username AS username, friend.name AS name
                ORDER BY p.timestamp DESC
            """, user_id=user_id)
            return [{
                'id': record["id"],
                'content': record["content"],
                'timestamp': str(record["timestamp"]),
                'username': record["username"],
                'name': record["name"]
            } for record in result]

    # Follow operations
    def follow_user(self, follower_id, followee_id) -> bool:
        with self.driver.session() as session:
            session.run("""
                MATCH (a:User) WHERE elementId(a) = $follower_id
                MATCH (b:User) WHERE elementId(b) = $followee_id
                MERGE (a)-[:FOLLOWS]->(b)
            """, follower_id=follower_id, followee_id=followee_id)
            return True

    def unfollow_user(self, follower_id, followee_id) -> bool:
        with self.driver.session() as session:
            result = session.run("""
                MATCH (a:User)-[r:FOLLOWS]->(b:User)
                WHERE elementId(a) = $follower_id AND elementId(b) = $followee_id
                DELETE r
            """, follower_id=follower_id, followee_id=followee_id)
            return True

    def get_followers(self, user_id) -> List[dict]:
        with self.driver.session() as session:
            result = session.run("""
                MATCH (follower:User)-[:FOLLOWS]->(u:User)
                WHERE elementId(u) = $user_id
                RETURN elementId(follower) AS id, follower.username AS username, follower.name AS name
            """, user_id=user_id)
            return [{'id': record["id"], 'username': record["username"], 'name': record["name"]} for record in result]

    def get_following(self, user_id) -> List[dict]:
        with self.driver.session() as session:
            result = session.run("""
                MATCH (u:User)-[:FOLLOWS]->(followee:User)
                WHERE elementId(u) = $user_id
                RETURN elementId(followee) AS id, followee.username AS username, followee.name AS name
            """, user_id=user_id)
            return [{'id': record["id"], 'username': record["username"], 'name': record["name"]} for record in result]
        
        