#!/usr/bin/env python3
"""Generate PWA icons for Personal Factory"""

try:
    from PIL import Image, ImageDraw, ImageFont
    import os
    
    def create_icon(size, filename):
        # Create a modern factory-themed icon
        img = Image.new('RGBA', (size, size), (99, 102, 241, 255))  # Indigo background
        draw = ImageDraw.Draw(img)
        
        # Draw factory building silhouette
        margin = size // 8
        building_width = size - 2 * margin
        building_height = size // 2
        
        # Main building
        building_rect = [margin, size - margin - building_height, size - margin, size - margin]
        draw.rectangle(building_rect, fill=(15, 23, 42, 255))  # Dark blue
        
        # Factory chimney
        chimney_width = size // 8
        chimney_height = size // 3
        chimney_x = size - margin - chimney_width - size // 6
        chimney_rect = [chimney_x, size - margin - building_height - chimney_height, 
                       chimney_x + chimney_width, size - margin - building_height]
        draw.rectangle(chimney_rect, fill=(15, 23, 42, 255))
        
        # Windows
        window_size = size // 12
        for i in range(2):
            for j in range(2):
                x = margin + (i + 1) * building_width // 3 - window_size // 2
                y = size - margin - building_height + (j + 1) * building_height // 3 - window_size // 2
                draw.rectangle([x, y, x + window_size, y + window_size], fill=(255, 255, 255, 200))
        
        # Gear/cog symbol for "factory"
        center_x, center_y = size // 2, size // 3
        gear_radius = size // 8
        
        # Simple gear teeth
        for angle in range(0, 360, 45):
            import math
            x1 = center_x + int(gear_radius * 0.8 * math.cos(math.radians(angle)))
            y1 = center_y + int(gear_radius * 0.8 * math.sin(math.radians(angle)))
            x2 = center_x + int(gear_radius * 1.2 * math.cos(math.radians(angle)))
            y2 = center_y + int(gear_radius * 1.2 * math.sin(math.radians(angle)))
            draw.line([(x1, y1), (x2, y2)], fill=(255, 255, 255, 255), width=size//32)
        
        # Center circle
        draw.ellipse([center_x - gear_radius//2, center_y - gear_radius//2,
                     center_x + gear_radius//2, center_y + gear_radius//2], 
                    fill=(255, 255, 255, 255))
        
        # Inner circle
        inner_radius = gear_radius // 4
        draw.ellipse([center_x - inner_radius, center_y - inner_radius,
                     center_x + inner_radius, center_y + inner_radius], 
                    fill=(99, 102, 241, 255))
        
        img.save(filename, 'PNG')
        print(f"Created {filename} ({size}x{size})")
    
    # Create both icon sizes
    create_icon(192, 'static/icon-192.png')
    create_icon(512, 'static/icon-512.png')
    
    print("PWA icons created successfully!")
    
except ImportError:
    print("PIL not available, creating placeholder icons...")
    # Create simple placeholder files
    with open('static/icon-192.png', 'wb') as f:
        # Minimal PNG header for 192x192 transparent image
        f.write(b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\xc0\x00\x00\x00\xc0\x08\x06\x00\x00\x00R\xdc\xb8\x1b\x00\x00\x00\x19tEXtSoftware\x00Adobe ImageReadyq\xc9e<\x00\x00\x00\x0eIDAT\x08\x1dc\xf8\x00\x00\x00\x01\x00\x01\x00\x00\x00\x00\x1a\x92Z\x84\x00\x00\x00\x00IEND\xaeB`\x82')
    
    with open('static/icon-512.png', 'wb') as f:
        # Minimal PNG header for 512x512 transparent image  
        f.write(b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x02\x00\x00\x00\x02\x00\x08\x06\x00\x00\x00\xf4x\xd4\xfa\x00\x00\x00\x19tEXtSoftware\x00Adobe ImageReadyq\xc9e<\x00\x00\x00\x0eIDAT\x08\x1dc\xf8\x00\x00\x00\x01\x00\x01\x00\x00\x00\x00\x1a\x92Z\x84\x00\x00\x00\x00IEND\xaeB`\x82')
    
    print("Placeholder icons created")
