import pymongo

# Configure basic MongoDB connection
# If production, use env variables
client = pymongo.MongoClient('mongodb://localhost:27017/')
db = client['healthcare_db']
hospitals_collection = db['hospitals']
