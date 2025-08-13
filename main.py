import logging
import requests
import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes
import json

# Logging
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)

# Bot token'ını buraya koy
BOT_TOKEN = "8423294877:AAGxbQnD_ZXZ1L0GDymPsTU7vEbECP64UlE"

class BookBot:
    def __init__(self):
        self.gutenberg_api = "https://gutendex.com/books"
        
    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Bot başlangıç komutu"""
        keyboard = [
            [InlineKeyboardButton("📚 Kitap Ara", callback_data='search_prompt')],
            [InlineKeyboardButton("🎲 Rastgele Kitap", callback_data='random')],
            [InlineKeyboardButton("📂 Kategoriler", callback_data='categories')],
            [InlineKeyboardButton("🔥 Popüler Kitaplar", callback_data='popular')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        welcome_text = """
📚 **Yasal Kitap Botuna Hoşgeldin!**

Bu bot ile **ücretsiz ve yasal** kitapları:
• 🔍 Arayabilirsin
• ⬇️ İndirebilirsin (PDF/EPUB)
• 📖 Okuyabilirsin

**70,000+** ücretsiz kitap Project Gutenberg'den!

Ne yapmak istersin?
        """
        
        await update.message.reply_text(
            welcome_text,
            parse_mode='Markdown',
            reply_markup=reply_markup
        )

    async def button_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Buton tıklama işlemleri"""
        query = update.callback_query
        await query.answer()
        
        if query.data == 'search_prompt':
            await query.message.reply_text(
                "🔍 **Kitap Ara**\n\n"
                "Aramak istediğin kitabın:\n"
                "• 📖 **Adını**\n"
                "• 👤 **Yazar adını**\n"
                "• 🏷️ **Konu başlığını**\n\n"
                "yazabilirsin. Örnek: *Sherlock Holmes*",
                parse_mode='Markdown'
            )
            context.user_data['waiting_for_search'] = True
            
        elif query.data == 'random':
            await self.get_random_book(query)
            
        elif query.data == 'categories':
            await self.show_categories(query)
            
        elif query.data == 'popular':
            await self.get_popular_books(query)
            
        elif query.data.startswith('book_'):
            book_id = query.data.split('_')[1]
            await self.get_book_details(query, book_id)
            
        elif query.data.startswith('download_'):
            book_id = query.data.split('_')[1]
            await self.download_book(query, book_id)

    async def search_books(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Kitap arama"""
        if not context.user_data.get('waiting_for_search'):
            return
            
        search_term = update.message.text
        context.user_data['waiting_for_search'] = False
        
        await update.message.reply_text("🔍 Aranıyor...")
        
        try:
            # Project Gutenberg API'den arama
            response = requests.get(f"{self.gutenberg_api}/?search={search_term}")
            data = response.json()
            
            if data['results']:
                await update.message.reply_text(f"📚 **{len(data['results'][:10])} kitap bulundu:**")
                
                for book in data['results'][:10]:  # İlk 10 sonuç
                    await self.send_book_preview(update, book)
            else:
                await update.message.reply_text(
                    "😔 Aradığın kitap bulunamadı.\n\n"
                    "💡 **İpucu:** Daha genel terimlerle ara.\n"
                    "Örnek: *Alice*, *Shakespeare*, *Science*"
                )
                
        except Exception as e:
            await update.message.reply_text("❌ Arama sırasında hata oluştu. Tekrar dene.")
            print(f"Arama hatası: {e}")

    async def send_book_preview(self, update, book):
        """Kitap önizlemesi gönder"""
        title = book.get('title', 'Bilinmiyor')
        authors = ', '.join([author['name'] for author in book.get('authors', [])])
        
        # İndirme sayısı popülerlik göstergesi
        download_count = book.get('download_count', 0)
        
        keyboard = [
            [InlineKeyboardButton("📖 Detaylar", callback_data=f"book_{book['id']}")],
            [InlineKeyboardButton("⬇️ İndir", callback_data=f"download_{book['id']}")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        preview_text = f"""
📚 **{title}**
👤 **Yazar:** {authors if authors else 'Bilinmiyor'}
📊 **İndirilme:** {download_count:,} kez
🆔 **ID:** {book['id']}
        """
        
        await update.message.reply_text(
            preview_text,
            parse_mode='Markdown',
            reply_markup=reply_markup
        )

    async def get_book_details(self, query, book_id):
        """Kitap detaylarını getir"""
        try:
            response = requests.get(f"{self.gutenberg_api}/{book_id}")
            book = response.json()
            
            title = book.get('title', 'Bilinmiyor')
            authors = ', '.join([author['name'] for author in book.get('authors', [])])
            subjects = ', '.join(book.get('subjects', [])[:3])  # İlk 3 konu
            languages = ', '.join(book.get('languages', []))
            download_count = book.get('download_count', 0)
            
            # İndirme formatları
            formats = book.get('formats', {})
            available_formats = []
            if 'application/pdf' in formats:
                available_formats.append('📄 PDF')
            if 'application/epub+zip' in formats:
                available_formats.append('📖 EPUB')
            if 'text/plain' in formats:
                available_formats.append('📝 TXT')
                
            keyboard = [
                [InlineKeyboardButton("⬇️ İndir", callback_data=f"download_{book_id}")],
                [InlineKeyboardButton("🔙 Geri", callback_data='search_prompt')]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            detail_text = f"""
📚 **{title}**

👤 **Yazar:** {authors if authors else 'Bilinmiyor'}
🏷️ **Konular:** {subjects if subjects else 'Belirtilmemiş'}
🌐 **Dil:** {languages.upper() if languages else 'EN'}
📊 **İndirilme:** {download_count:,} kez

📁 **Mevcut Formatlar:**
{', '.join(available_formats) if available_formats else 'Sadece metin'}
            """
            
            await query.message.reply_text(
                detail_text,
                parse_mode='Markdown',
                reply_markup=reply_markup
            )
            
        except Exception as e:
            await query.message.reply_text("❌ Kitap detayları alınamadı.")
            print(f"Detay hatası: {e}")

    async def download_book(self, query, book_id):
        """Kitap indirme linkleri"""
        try:
            response = requests.get(f"{self.gutenberg_api}/{book_id}")
            book = response.json()
            
            title = book.get('title', 'Bilinmiyor')
            formats = book.get('formats', {})
            
            # İndirme butonları
            buttons = []
            if 'application/pdf' in formats:
                buttons.append([InlineKeyboardButton("📄 PDF İndir", url=formats['application/pdf'])])
            if 'application/epub+zip' in formats:
                buttons.append([InlineKeyboardButton("📖 EPUB İndir", url=formats['application/epub+zip'])])
            if 'text/plain; charset=utf-8' in formats:
                buttons.append([InlineKeyboardButton("📝 TXT İndir", url=formats['text/plain; charset=utf-8'])])
            
            if buttons:
                reply_markup = InlineKeyboardMarkup(buttons)
                await query.message.reply_text(
                    f"📚 **{title}**\n\n⬇️ **İndirmek için format seç:**",
                    parse_mode='Markdown',
                    reply_markup=reply_markup
                )
            else:
                await query.message.reply_text("😔 Bu kitap için indirme linki bulunamadı.")
                
        except Exception as e:
            await query.message.reply_text("❌ İndirme linkleri alınamadı.")
            print(f"İndirme hatası: {e}")

    async def get_random_book(self, query):
        """Rastgele kitap öner"""
        try:
            response = requests.get(f"{self.gutenberg_api}/?page=1")
            data = response.json()
            
            import random
            random_book = random.choice(data['results'])
            
            await query.message.reply_text("🎲 **Sana rastgele bir kitap seçtim:**")
            # Fake update objesi oluştur
            class FakeUpdate:
                def __init__(self, message):
                    self.message = message
            
            fake_update = FakeUpdate(query.message)
            await self.send_book_preview(fake_update, random_book)
            
        except Exception as e:
            await query.message.reply_text("❌ Rastgele kitap getirilemedi.")
            print(f"Rastgele kitap hatası: {e}")

    async def show_categories(self, query):
        """Popüler kategorileri göster"""
        categories = [
            "Fiction", "Science", "History", "Philosophy", 
            "Literature", "Adventure", "Mystery", "Romance"
        ]
        
        keyboard = []
        for i in range(0, len(categories), 2):
            row = [InlineKeyboardButton(f"📂 {categories[i]}", callback_data=f"cat_{categories[i].lower()}")]
            if i + 1 < len(categories):
                row.append(InlineKeyboardButton(f"📂 {categories[i+1]}", callback_data=f"cat_{categories[i+1].lower()}"))
            keyboard.append(row)
            
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.message.reply_text(
            "📂 **Kategoriler:**\n\nHangi konuda kitap arıyorsun?",
            parse_mode='Markdown',
            reply_markup=reply_markup
        )

    async def get_popular_books(self, query):
        """Popüler kitapları getir"""
        try:
            # En çok indirilen kitapları al
            response = requests.get(f"{self.gutenberg_api}/?sort=popular")
            data = response.json()
            
            await query.message.reply_text("🔥 **En Popüler Kitaplar:**")
            
            for book in data['results'][:10]:
                class FakeUpdate:
                    def __init__(self, message):
                        self.message = message
                
                fake_update = FakeUpdate(query.message)
                await self.send_book_preview(fake_update, book)
                
        except Exception as e:
            await query.message.reply_text("❌ Popüler kitaplar getirilemedi.")
            print(f"Popüler kitap hatası: {e}")

def main():
    """Ana fonksiyon"""
    bot = BookBot()
    
    # Bot uygulaması oluştur
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Handler'ları ekle
    application.add_handler(CommandHandler("start", bot.start))
    application.add_handler(CallbackQueryHandler(bot.button_handler))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, bot.search_books))
    
    # Botu başlat
    print("🤖 Bot başlatılıyor...")
    application.run_polling()

if __name__ == '__main__':
    main()
