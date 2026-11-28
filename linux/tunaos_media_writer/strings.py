"""Every user-visible string, in one place for later localization.

Keep jargon off the main path: no "OCI", "bootc", "EROFS", "layer".
"""

import gettext

_ = gettext.translation("tunaos-media-writer", fallback=True).gettext

APP_NAME = _("TunaOS Media Writer")
INSTALL_DOCS_URL = "https://tunaos.org/docs"

# Step 1: choose
CATALOG_LOADING = _("Loading the list of systems…")
CHOOSE_TITLE = _("Choose your desktop")
CHOOSE_DESCRIPTION = _("Pick how your computer should look and feel.")
BASE_GROUP = _("System")
BASE_ROW = _("Based on")
CONTINUE = _("Continue")
OPEN_REQUEST = _("Open build request…")
OPEN_REQUEST_TITLE = _("Open a build request from iso.tunaos.org")
SOURCE_LABEL = _("{desktop} on {base}")
REQUEST_FILTER = _("Build requests")
REQUEST_UNREADABLE = _("That file is not a build request from iso.tunaos.org.")
NO_TARGETS_FOR_HOST = _("No systems are available for this computer.")

# Links from iso.tunaos.org (--target / tunaos-media-writer://build?target=)
LINK_INVALID = _("That link could not be read.")
LINK_UNKNOWN_TARGET = _("The system in that link is not available.")
LINK_BUSY = _("Finish or cancel the current job, then open the link again.")

# Step 2: destination
DESTINATION_TITLE = _("Choose a USB stick")
CELL_IMAGE = _("Installer image: {digest}")
DRIVES_GROUP = _("USB sticks")
DRIVES_GROUP_DESCRIPTION = _("Everything on the USB stick you pick will be erased.")
NO_DRIVES_TITLE = _("Plug in a USB stick")
NO_DRIVES_SUBTITLE = _("It will show up here. 8 GB or larger works best.")
SAVE_GROUP = _("Or")
SAVE_ISO = _("Save ISO file only…")
SAVE_ISO_SUBTITLE = _("Write it to a USB stick later with another tool")
SAVE_DIALOG_TITLE = _("Save ISO file")
ERASE_HEADING = _("Erase {name} ({size})?")
ERASE_BODY = _("Everything on it will be deleted.")
ERASE_BODY_CELL = _("Everything on it will be deleted. The installer image is {digest}.")
ERASE = _("Erase")
CANCEL = _("Cancel")
DRIVE_FALLBACK_NAME = _("USB drive")
DRIVE_BUS = {
    "usb": _("USB"),
    "sd": _("SD card"),
    "other": _("Drive"),
}

# Step 3: progress
STAGE_PREPARING = _("Getting ready")
STAGE_DOWNLOADING = _("Downloading")
STAGE_BUILDING = _("Building")
STAGE_WAITING_PERMISSION = _("Waiting for permission")
STAGE_WRITING = _("Writing")
STAGE_VERIFYING = _("Verifying")
STAGE_CANCELLING = _("Cancelling")
PROGRESS_KEEP_PLUGGED = _("Keep the USB stick plugged in until this finishes.")
PROGRESS_SAVE = _("Saving to {path}")
PROGRESS_PERCENT = _("{percent}%")
PROGRESS_BYTES = _("{current} of {total}")
CANCELLED = _("Cancelled")

# Step 4: done
DONE_DRIVE_TITLE = _("Your USB stick is ready")
DONE_DRIVE_BODY = _("Restart your computer and boot from it.")
DONE_FILE_TITLE = _("Your ISO file is saved")
DONE_FILE_BODY = _("Saved to {path}")
SHOW_IN_FILES = _("Show in Files")
INSTALL_DOCS = _("How to install TunaOS")
START_OVER = _("Make another")

# Errors
ERROR_TITLE = {
    "network": _("Could not download TunaOS"),
    "storage": _("Not enough space"),
    "permission": _("Permission was not granted"),
    "device-changed": _("The USB stick changed"),
    "verify-mismatch": _("The USB stick did not verify"),
    "engine": _("Building TunaOS failed"),
    "usage": _("Something went wrong"),
}
ERROR_TITLE_FALLBACK = _("Something went wrong")
ERROR_HELPER_MISSING = _("The TunaOS Media Writer installation is incomplete. Reinstall it and try again.")
ERROR_HELPER_CRASHED = _("The writer stopped unexpectedly.")
ERROR_UNMOUNT = _("The USB stick is in use. Close any files open on it and try again.")
ERROR_DRIVE_GONE = _("The USB stick was removed. Plug it back in and try again.")
ERROR_OPEN_DEVICE = _("Could not open the USB stick for writing.")
CELL_DIGEST_CHANGED = _("The installer image changed since the link was made. Ask for a fresh link and try again.")
CELL_FETCHED = _("Fetched installer image {manifest}.")
TRY_AGAIN = _("Try again")
SHOW_DETAILS = _("Show details")
ERROR_PERMISSION = _("Writing to the USB stick needs your permission. Try again and confirm when asked.")
DETAILS_TITLE = _("Details")
COPY = _("Copy")
COPIED = _("Copied")
ABOUT = _("About TunaOS Media Writer")
QUIT_HEADING = _("Quit while working?")
QUIT_BODY = _("If you quit now, you will have to start again, and a USB stick that was being written will not start your computer.")
QUIT_KEEP = _("Keep Working")
QUIT = _("Quit")

# Start page: pick a mode
START_TITLE = _("What would you like to do?")
MODE_MIGRATE = _("Move this computer to TunaOS")
MODE_MIGRATE_SUBTITLE = _("Switch the system this computer runs. Your files stay.")
MODE_WRITE = _("Write a USB installer")
MODE_WRITE_SUBTITLE = _("Make a USB stick that installs TunaOS on any computer")
BACK_TO_START = _("Back to the start")

# Move this computer to TunaOS
MIGRATE_PROBING = _("Checking this computer…")
MIGRATE_UNAVAILABLE_TITLE = _("This computer cannot move to TunaOS from here")
MIGRATE_NOT_BOOTC = _("This computer is not a bootc system yet. Write a USB installer instead.")
MIGRATE_PROBE_PERMISSION = _("Checking this computer needs your permission. Try again and confirm when asked.")
MIGRATE_CHOOSE_TITLE = _("Choose a system")
MIGRATE_CHOOSE_DESCRIPTION = _("This computer switches to the system you pick the next time it restarts.")
MIGRATE_NO_OFFERS = _("No other systems are available for this computer.")
MIGRATE_CHECKING = _("Checking {name}…")
MIGRATE_COMPATIBLE = _("Compatible with this computer")
MIGRATE_INCOMPATIBLE = _("Not compatible with this computer")
MIGRATE_UNCHECKED = _("Could not check this system")
MIGRATE_CHECK_FAILED = _("The check stopped unexpectedly.")
MIGRATE_PLAN_TITLE = _("What will happen")
MIGRATE_ROUTE_NOT_READY = _("Moving this computer to that system is not supported yet.")
MIGRATE_CONFIRM_TITLE = _("Confirm the move")
MIGRATE_CONFIRM_BODY = _("This computer will switch to {name}. Type “{word}” or “migrate” to continue. You will be asked for your password.")
MIGRATE_CONFIRM_ENTRY = _("Type here")
MIGRATE_START = _("Move to {name}")
MIGRATE_RUNNING = _("Moving to {name}")
MIGRATE_RUNNING_HINT = _("Keep this computer on and plugged in. This can take a while.")
MIGRATE_DONE_TITLE = _("Restart to finish")
MIGRATE_DONE_BODY = _("{name} starts the next time this computer restarts.")
MIGRATE_REBOOT = _("Restart now")
MIGRATE_REBOOT_FAILED = _("Could not restart. Restart from the system menu.")
MIGRATE_FAILED_TITLE = _("Moving to {name} failed")
MIGRATE_FAILED_FALLBACK = _("The move stopped unexpectedly.")
MIGRATE_PERMISSION = _("Moving this computer needs your permission. Try again and confirm when asked.")
MIGRATE_OTHER_SYSTEM = _("Choose another system")
MIGRATE_QUIT_BODY = _("Quitting now can stop the move part way through.")
