function requireEnvironmentVariable(name) {
  const value = process.env[name];

  if (!value) {
    throw new Error(`Missing required environment variable: ${name}`);
  }

  return value;
}


function createServiceUser(databaseName, usernameVariable, passwordVariable) {
  const serviceDatabase = db.getSiblingDB(databaseName);

  serviceDatabase.createUser({
    user: requireEnvironmentVariable(usernameVariable),
    pwd: requireEnvironmentVariable(passwordVariable),
    roles: [
      {
        role: "readWrite",
        db: databaseName,
      },
    ],
  });

  print(`Created service user for ${databaseName}`);
}


createServiceUser(
  "resource_db",
  "RESOURCE_DB_USERNAME",
  "RESOURCE_DB_PASSWORD",
);

createServiceUser(
  "reservation_db",
  "RESERVATION_DB_USERNAME",
  "RESERVATION_DB_PASSWORD",
);
