# ADX to Fabric Metadata Migration Tool - GUI Application

## Quick Start

### Option 1: Launch with Scripts (Recommended)

**Windows:**
1. Double-click `launch.bat` (or `launch.ps1` for PowerShell)
2. The application will automatically:
   - Create a Python virtual environment
   - Install all dependencies
   - Launch the GUI

### Option 2: Manual Launch

```bash
# Install dependencies
pip install -r requirements.txt

# Run the application
python app.py
```

## Using the Application

### 1. Enter Configuration

Fill in the following fields in the blue application window:

- **ADX Cluster URI**: Your Azure Data Explorer cluster URL
  - Example: `https://mycluster.eastus.kusto.windows.net`

- **ADX Database**: Name of the database to migrate from
  - Example: `MyDatabase`

- **Fabric Cluster URI**: Your Microsoft Fabric Eventhouse cluster URL
  - Example: `https://my-fabric.kusto.data.microsoft.com`

- **Fabric Database**: Name of the destination database/eventhouse
  - Example: `MyEventhouse`

- **Fabric Workspace ID**: The UUID of your Fabric workspace
  - Example: `12345678-1234-1234-1234-123456789abc`
  - Find this in Fabric Portal → Workspace Settings → Workspace ID

### 2. Start Migration

1. Click the **"Start Migration"** button
2. The migration will begin and you'll see real-time progress in the log window
3. Watch for:
   - ✅ Table metadata extraction and deployment (using .create-merge)
   - ✅ Function migration (using .create-or-alter)
   - ✅ Materialized view migration (using .create-or-alter)
   - ✅ Policy migration
   - ✅ Progress updates

**Note**: The tool uses conflict-free commands (.create-merge, .create-or-alter) so re-running is safe!

### 3. Monitor Progress

The log window shows:
- INFO messages about migration progress
- Details about each table, function, and policy migrated
- Any warnings or errors encountered
- Completion status

### 4. Migration Complete

When migration finishes:
- A popup message confirms success or failure
- The status bar shows "Migration completed successfully!"
- Review the logs for detailed results

## Authentication

The application uses **Azure AD Interactive Login**:
- A browser window will open for authentication
- Sign in with your Azure account
- Credentials are cached for subsequent runs
- You must have:
  - Read access to the source ADX cluster
  - Admin access to the destination Fabric Eventhouse

## What Gets Migrated?

The GUI migrates **metadata only** (no historical data):
- ✅ **Table Schemas**: All columns, types, and structure (using .create-merge)
- ✅ **Folders**: Table organization preserved
- ✅ **Docstrings**: Table descriptions
- ✅ **Functions**: User-defined functions (using .create-or-alter)
- ✅ **Materialized Views**: Precomputed views (using .create-or-alter)
- ✅ **Policies**: Retention and caching policies

**Why conflict-free commands?**
- `.create-merge` for tables: Merges schema if table exists, creates if it doesn't
- `.create-or-alter` for functions/views: Updates if exists, creates if it doesn't
- Safe to re-run multiple times without errors!

## Troubleshooting

### "Python is not installed"
- Install Python 3.8+ from https://www.python.org
- Make sure to check "Add Python to PATH" during installation

### "Failed to install dependencies"
- Ensure you have internet connectivity
- Try running: `pip install --upgrade pip`
- Then re-launch the application

### "Migration failed"
- Check the logs for specific error messages
- Verify your cluster URIs are correct
- Ensure you have proper permissions
- Check network connectivity to both clusters

### Authentication Issues
- Clear Azure credentials: Delete `%USERPROFILE%\.azure` folder
- Re-launch the application
- Sign in again when prompted

## Creating a Standalone Executable (Optional)

To create a standalone `.exe` file that doesn't require Python:

```bash
# Install PyInstaller
pip install pyinstaller

# Create executable
pyinstaller --onefile --windowed --name "ADX-Metadata-Migration" app.py

# Find executable in: dist\ADX-Metadata-Migration.exe
```

## Support

For issues or questions:
1. Check the logs in the GUI window
2. Review the `logs/` folder for detailed log files
3. Consult the main [README.md](README.md) for advanced usage

## Command-Line Alternative

The GUI is for **metadata migration only**. For the same metadata migration via command-line:

```bash
python main.py --metadata-only
```

See [IMPLEMENTATION_GUIDE.md](IMPLEMENTATION_GUIDE.md) for full documentation.
