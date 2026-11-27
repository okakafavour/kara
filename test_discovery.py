from app.skills.applications.discovery import ApplicationDiscovery

discovery = ApplicationDiscovery()

applications = discovery.discover()

print("=" * 50)
print(f"DISCOVERED {len(applications)} APPLICATIONS")
print("=" * 50)

for application in applications[:30]:
    print(
        f"Name: {application.name}\n"
        f"ID: {application.app_id}\n"
        f"Generic name: {application.generic_name}\n"
        f"Desktop file: {application.desktop_file}\n"
    )
