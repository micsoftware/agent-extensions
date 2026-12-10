# Windows desktop starter

Use an installed .NET SDK and the official [Avalonia templates](https://docs.avaloniaui.net/docs/get-started/) when Avalonia matches the requested UI. Check `dotnet new list avalonia`; if absent, install `Avalonia.Templates` with the user's normal package source and then run `dotnet new avalonia.mvvm -o <ProjectName>`. Keep application logic separate from views, and create one working screen or command that demonstrates the core journey.

Record Windows version, required SDK, launch command, storage location, and any OS capabilities in the project README. Include keyboard and scaling behavior in the acceptance plan. Add packaging, signing, auto-update, native permissions, and external integrations only when they are part of the requested scope. Verify actual desktop interaction with an authorized computer-use tool before claiming UI acceptance; a build alone verifies compilation.
