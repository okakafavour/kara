from app.projects.context import ProjectContext


print("=" * 40)
print("Project Context Test")
print("=" * 40)


context = ProjectContext()


print("\nBefore Set")
print("Current:", context.get_current())


print("\nSetting Uber...")

project = context.set_current("Uber")

print("Current:", project)


print("\nCurrent Name")
print(context.current_name())


print("\nHas Current?")
print(context.has_current())


print("\nClearing...")

context.clear()


print("\nAfter Clear")
print("Current:", context.get_current())


print("\nHas Current?")
print(context.has_current())