import os
import logging
import pandas as pd
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes

# --- CONFIGURATION ---
# The API Token provided by the user
BOT_TOKEN = "8721391950:AAEJQkUaGwZvqf-oMMk9k81Eelbhh4LZBYo"

# Setup logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Sends a welcome message when the command /start is issued."""
    await update.message.reply_text(
        "👋 Hello! Send me a .txt file containing your Hotmail data.\n\n"
        "I will extract the **Email** and **Password** from lines like:\n"
        "`email|password|extra_data...`\n\n"
        "And send you an Excel file back!"
    )

async def handle_document(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Processes the uploaded .txt file."""
    document = update.message.document
    
    # Check if it's a text file
    if not document.file_name.lower().endswith('.txt'):
        await update.message.reply_text("❌ Please upload a .txt file.")
        return

    status_message = await update.message.reply_text("⏳ Processing your file...")

    try:
        # Download the file
        file = await context.bot.get_file(document.file_id)
        file_path = f"temp_{document.file_id}.txt"
        await file.download_to_drive(file_path)

        extracted_data = []

        # Read and parse the file
        # We use errors='ignore' to handle messy characters in the long hash strings
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            for line in f:
                line = line.strip()
                if not line or '|' not in line:
                    continue
                
                # Split by pipe '|'
                parts = line.split('|')
                
                # We only need the first two columns (Email and Password)
                if len(parts) >= 2:
                    email = parts[0].strip()
                    password = parts[1].strip()
                    extracted_data.append({
                        "Email": email,
                        "Password": password
                    })

        # Remove the temporary downloaded txt file
        if os.path.exists(file_path):
            os.remove(file_path)

        if not extracted_data:
            await status_message.edit_text("❌ No valid data found in the file. Ensure lines use the '|' separator.")
            return

        # Create Excel file using pandas
        df = pd.DataFrame(extracted_data)
        output_filename = f"Extracted_Accounts.xlsx"
        df.to_excel(output_filename, index=False)

        # Send the Excel file back
        with open(output_filename, 'rb') as excel_file:
            await update.message.reply_document(
                document=excel_file,
                filename=output_filename,
                caption=f"✅ Done! Extracted {len(extracted_data)} accounts."
            )

        # Cleanup the generated excel file
        if os.path.exists(output_filename):
            os.remove(output_filename)
        
        await status_message.delete()

    except Exception as e:
        logging.error(f"Error processing file: {e}")
        await status_message.edit_text(f"⚠️ An error occurred: {str(e)}")

if __name__ == '__main__':
    # Initialize the application
    application = ApplicationBuilder().token(BOT_TOKEN).build()
    
    # Add handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(MessageHandler(filters.Document.FileExtension("txt"), handle_document))
    
    print("--- Bot is running ---")
    print("Press Ctrl+C to stop.")
    application.run_polling()
