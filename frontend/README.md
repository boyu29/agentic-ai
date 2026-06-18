# Local AI Chat Agent - Frontend

React TypeScript frontend for the Local AI Chat Agent with a modern, responsive chat interface.

## Features

- 🎨 Modern, responsive chat UI
- ⚡ Real-time messaging with streaming support
- 🎯 TypeScript for type safety
- 🌊 Tailwind CSS for styling
- 📱 Mobile-friendly design
- 🔄 Auto-scrolling chat window
- 💬 Message history and context
- 🔌 Connection status indicators
- ⚠️ Error handling and retry mechanisms

## Quick Start

### 1. Install Dependencies

```bash
# Install Node.js dependencies
npm install

# Or with yarn
yarn install
```

### 2. Configure Environment (Optional)

Create a `.env` file to override the default backend URL:

```env
REACT_APP_API_URL=http://localhost:8000
```

### 3. Start Development Server

```bash
# Start the development server
npm start

# Or with yarn
yarn start
```

The app will open at http://localhost:3000

### 4. Build for Production

```bash
# Create production build
npm run build

# Or with yarn
yarn build
```

## Project Structure

```
frontend/
├── public/
│   ├── index.html           # HTML template
│   └── manifest.json        # PWA manifest
├── src/
│   ├── components/          # React components
│   │   ├── ChatInput.tsx    # Message input component
│   │   ├── ChatMessage.tsx  # Individual message component
│   │   └── ChatWindow.tsx   # Main chat display
│   ├── context/
│   │   └── ChatContext.tsx  # React context for state management
│   ├── hooks/
│   │   └── useChat.ts       # Custom chat hook
│   ├── services/
│   │   └── api.ts           # API service layer
│   ├── types/
│   │   └── index.ts         # TypeScript type definitions
│   ├── App.tsx              # Main app component
│   ├── index.tsx            # App entry point
│   └── index.css            # Global styles
├── package.json             # Dependencies and scripts
├── tailwind.config.js       # Tailwind CSS configuration
├── postcss.config.js        # PostCSS configuration
└── README.md               # This file
```

## Components

### ChatWindow
Main chat display component that shows message history and handles auto-scrolling.

### ChatMessage
Individual message component with:
- User/AI message styling
- Timestamp display
- Loading indicators for streaming
- Avatar icons

### ChatInput
Message input component featuring:
- Auto-resizing textarea
- Character count
- Send button with loading states
- Keyboard shortcuts (Enter to send, Shift+Enter for new line)

### App
Root component that orchestrates the entire chat interface with:
- Header with connection status
- Clear chat functionality
- Health check integration

## State Management

The app uses React Context for state management with:

### ChatContext
Provides:
- Message history
- Loading states
- Error handling
- Connection status

### useChat Hook
Custom hook that handles:
- API communication
- Message sending/receiving
- Streaming responses
- Error handling
- Health checks

## API Integration

### ApiService
Service layer for backend communication:
- `sendMessage()` - Regular message sending
- `sendStreamingMessage()` - Streaming responses
- `checkHealth()` - Backend health check
- `testConnection()` - Connection verification

### Error Handling
Comprehensive error handling for:
- Network connection issues
- Backend service errors
- Databricks service errors
- Invalid responses

## Styling

### Tailwind CSS
Modern utility-first CSS framework with:
- Responsive design
- Custom color scheme
- Smooth animations
- Consistent spacing

### Custom Styles
Additional custom styles for:
- Smooth animations
- Custom scrollbars
- Loading indicators
- Message transitions

## Development

### Available Scripts

```bash
npm start          # Start development server
npm run build      # Create production build
npm test           # Run tests
npm run eject      # Eject from Create React App (not recommended)
```

### Development Tips

1. **Hot Reload**: Changes are automatically reflected in the browser
2. **TypeScript**: Use TypeScript for better development experience
3. **Linting**: Follow ESLint rules for consistent code style
4. **Testing**: Write tests for components and hooks

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `REACT_APP_API_URL` | Backend API URL | `http://localhost:8000` |

## Features in Detail

### Streaming Responses
- Real-time message display as the AI types
- Smooth character-by-character updates
- Proper handling of connection interruptions

### Responsive Design
- Mobile-first design approach
- Adaptive layouts for different screen sizes
- Touch-friendly interface elements

### Accessibility
- Keyboard navigation support
- Screen reader friendly
- High contrast support
- Focus management

### Performance
- Optimized re-renders with React hooks
- Efficient state updates
- Lazy loading where appropriate
- Minimal bundle size

## Browser Support

- Chrome 90+
- Firefox 88+
- Safari 14+
- Edge 90+

## Troubleshooting

### Common Issues

**App Won't Start**
- Check Node.js version (requires 16+)
- Clear node_modules and reinstall: `rm -rf node_modules package-lock.json && npm install`
- Check for port conflicts (default: 3000)

**Can't Connect to Backend**
- Verify backend is running on port 8000
- Check REACT_APP_API_URL environment variable
- Check browser console for CORS errors

**Styling Issues**
- Ensure Tailwind CSS is properly configured
- Check postcss.config.js
- Verify tailwind.config.js paths

**TypeScript Errors**
- Check type definitions in src/types/
- Ensure all imports are correct
- Run `npm run build` to check for build errors

### Performance Tips

1. Use React DevTools to profile components
2. Monitor network requests in browser DevTools
3. Check bundle size with `npm run build`
4. Use lighthouse for performance audits

## Contributing

1. Follow TypeScript best practices
2. Use functional components with hooks
3. Write clear, descriptive component props
4. Add proper error boundaries
5. Test on multiple screen sizes
