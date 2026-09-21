function requireEnvironmentVariable(name) {
  const value = process.env[name];

  if (!value) {
    throw new Error(`Missing required environment variable: ${name}`);
  }

  return value;
}


const accessDatabase = db.getSiblingDB("access_db");

accessDatabase.createUser({
  user: requireEnvironmentVariable("ACCESS_DB_USERNAME"),
  pwd: requireEnvironmentVariable("ACCESS_DB_PASSWORD"),
  roles: [
    {
      role: "readWrite",
      db: "access_db",
    },
  ],
});

print("Created service user for access_db");
