// MongoDB initialization script
// This script runs automatically when the MongoDB container is first created
// It initializes the database, creates collections, and sets up basic configuration

print('Starting MongoDB initialization...');

// Get environment variables with defaults
const rootUser = process.env.MONGO_INITDB_ROOT_USERNAME || 'root';
const rootPassword = process.env.MONGO_INITDB_ROOT_PASSWORD || 'rootpassword';
const dbName = 'insider_threat_db';

// Switch to the application database
db = db.getSiblingDB(dbName);

print(`Initializing database: ${dbName}`);

// Create collections explicitly to avoid "collection not found" warnings
const collections = [
    'logs',
    'users',
    'devices',
    'events',
    'compliance',
    'scans'
];

collections.forEach(function(collectionName) {
    try {
        db.createCollection(collectionName);
        print(`Created collection: ${collectionName}`);
    } catch (e) {
        if (e.codeName === 'NamespaceExists') {
            print(`Collection ${collectionName} already exists, skipping...`);
        } else {
            print(`Warning: Could not create collection ${collectionName}: ${e.message}`);
        }
    }
});

// Create a basic application user (optional - the app uses root for now)
// Uncomment and modify if you want a dedicated app user
/*
try {
    db.createUser({
        user: 'insider_threat_user',
        pwd: 'change_this_password',
        roles: [
            {
                role: 'readWrite',
                db: dbName
            }
        ]
    });
    print('Created application user: insider_threat_user');
} catch (e) {
    if (e.codeName === 'DuplicateKey') {
        print('User insider_threat_user already exists, skipping...');
    } else {
        print(`Warning: Could not create user: ${e.message}`);
    }
}
*/

// Initialize config database collections to suppress warnings
db = db.getSiblingDB('config');
try {
    db.createCollection('settings');
    print('Created config.settings collection');
} catch (e) {
    if (e.codeName !== 'NamespaceExists') {
        print(`Note: config.settings - ${e.message}`);
    }
}

// Initialize local database collections to suppress warnings
db = db.getSiblingDB('local');
try {
    // These are typically created by MongoDB itself, but we create them to avoid warnings
    // Only do this if MongoDB hasn't created them yet
    const localCollections = db.getCollectionNames();

    if (!localCollections.includes('replset.minvalid')) {
        // Note: These are internal replication collections
        // We don't actually create them as MongoDB manages these
        print('Note: replset collections are managed by MongoDB');
    }
} catch (e) {
    print(`Note: local database - ${e.message}`);
}

print('MongoDB initialization completed successfully!');
