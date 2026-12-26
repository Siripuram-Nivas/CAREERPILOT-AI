# CareerPilot AI - UI/UX Design Specification

## 1. Design Identity

**Theme:** Fresh Career Growth + Fixed Left Sidebar + Minimal Professional Design

The interface must look like a premium, clean, modern SaaS product.

**Avoid:** Excessive gradients, neon colours, glowing effects, cluttered layouts, and unnecessary animations.

## 2. Colour Palette

| Design Token | Colour | Usage |
|-------------|--------|-------|
| Main background | `#F8F7F0` | Page background |
| Primary green | `#166534` | Primary actions, active sidebar items, essential highlights |
| Accent mint | `#A7F3D0` | Subtle indicators, progress highlights, selected states |
| Primary text | `#202923` | Main body text |
| Secondary text | `#718078` | Description text, metadata |
| Card background | `#FFFFFF` | Cards, modals, containers |
| Border | `#E5E7EB` | Input borders, dividers, card borders |
| Success | `#DCFCE7` | Success states, positive indicators |
| Warning | `#FEF3C7` | Warnings, attention areas |
| Error | `#FEE2E2` | Error states, negative indicators |

## 3. Typography

- **Headings:** Plus Jakarta Sans (or system fallback: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial)
- **Body:** Inter (or system fallback: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", "Noto Sans", sans-serif, "Apple Color Emoji", "Segoe UI Emoji", "Segoe UI Symbol")
- **Numeric metrics:** Inter with tabular figures
- **Font sizes:** Consistent hierarchy (h1: 2xl, h2: lg, h3: md, body: base)
- **Line height:** 1.5-1.6 for body text
- **Letter tracking:** Tight for headings, normal for body

## 4. Layout

### 4.1 Overall Structure

- **Fixed left sidebar** (approximately 260px on desktop, collapsible to icon-only on mobile)
- **Responsive main content area** that fills remaining width
- **8px spacing system** throughout
- **16px corner radii** for cards and interactive elements
- **Subtle borders** (1px, color `#E5E7EB`)
- **Soft shadows** (elevation 1-2 for cards, no heavy shadows)

### 4.2 Desktop Layout

```
+----------------------------------------------------------+
| Sidebar (260px)                                          |
|  - Navigation items with icons                           |
|  - Active item highlighted in primary green              |
|  - User profile at bottom                                |
+----------------------------------------------------------+
|                            +----------------------------+ |
|                            |        Main Content        | |
|                            |  (fills remaining width)   | |
|                            +----------------------------+ |
|                            |                          | |
|                            |                          | |
+----------------------------------------------------------+
```

### 4.3 Tablet Layout

- Sidebar width adjusts to approximately 200px
- Content area fills remaining width
- Navigation items may wrap or condense

### 4.4 Mobile Layout

- Sidebar transforms to hamburger menu
- Full-width navigation drawer
- Content area full-width
- Touch-friendly tap targets (minimum 44px height)

## 5. Navigation

### 5.1 Primary Navigation Items (Fixed in Sidebar)

1. **Overview** - Home/dashboard view
2. **My Profile** - Student profile management
3. **Career Discovery** - Browse career paths
4. **AI Recommendations** - AI-powered career recommendations
5. **Skill Gap Analysis** - Compare skills with career requirements
6. **Learning Roadmap** - Personalized learning path
7. **Placement Preparation** - Placement readiness and tracking
8. **Progress Analytics** - Progress visualization
9. **AI Career Coach** - Chat with AI career coach
10. **AI Lab / Reasoning Details** - AI algorithm demonstrations
11. **Settings** - User preferences and account

### 5.2 Navigation States

- **Active:** Item highlighted in primary green (`#166534`) with mint accent accent
- **Hover:** Background highlight in mint (`#A7F3D0`) tint
- **Disabled:** Reduced opacity, not interactive
- **Keyboard Focus:** Visible focus ring (accessibility compliant)

### 5.3 Lucide React Icons

Use appropriate icons for each navigation item. All icons should be consistent in style and size.

## 6. Component Design

### 6.1 Card Component

- Background: `#FFFFFF`
- Border: 1px solid `#E5E7EB`
- Corner radius: 16px
- Padding: 24px internal, 8px external spacing
- Shadow: elevation 1, color `#00000005`

### 6.2 Metric Card

- Display key metrics (career readiness, progress percentage, etc.)
- Large numeric display with supporting label
- Subtle background tint based on metric type
- Hover interaction with lift effect

### 6.3 Progress Bar

- Height: 8px
- Background: `#E5E7EB`
- Progress fill: Primary green (`#166534`) for completed
- Mint accent (`#A7F3D0`) for partial completion
- Corner radius: 4px
- Accessible: ARIA-label, role="progressbar"

### 6.4 Status Labels

- **Success:** Background `#DCFCE7`, text `#166534`
- **Warning:** Background `#FEF3C7`, text `#92400E`
- **Error:** Background `#FEE2E2`, text `#EF4444`
- **Info:** Background `#E0F7FA`, text `#0891b2`

### 6.5 Table Rows

- Alternating row colors: `#FFFFFF` and `#F8F7F0`
- Hover state: Background `#F1F5F9`
- Selected row: Background `#EBF8FF` with checkmark

## 7. Form Elements

### 7.1 Input Fields

- Border: 1px solid `#E5E7EB`
- Border radius: 8px
- Padding: 8px 12px
- Focus border: Primary green (`#166534`) 2px solid
- Invalid border: Error (`#FEE2E2`) 2px solid
- placeholder color: `#718078`

### 7.2 Select Dropdown

- Background: `#FFFFFF`
- Border: 1px solid `#E5E7EB`
- Border radius: 8px
- Padding: 8px 12px
- Focus state same as inputs
- Option background: `#FFFFFF`
- Option hover: `#F8F7F0`

### 7.3 Textarea

- Same border as inputs
- Minimum height: 80px
- Resizable: vertical (user resize)

### 7.4 Button Styles

**Primary Button:**
- Background: `#166534`
- Color: `#FFFFFF`
- Border: none
- Border radius: 8px
- Padding: 10px 24px
- Hover: background `#14532d`
- Active: background `#124a27`
- Disabled: background `#9CA3AF`, color `#E5E7EB`

**Secondary Button:**
- Background: transparent
- Color: `#166534`
- Border: 1px solid `#E5E7EB`
- Border radius: 8px
- Padding: 10px 24px
- Hover: background `#F8F7F0`
- Active: background `#E5E7EB`

**Danger Button:**
- Background: `#FEE2E2`
- Color: `#EF4444`
- Border: none
- Border radius: 8px
- Padding: 10px 24px
- Hover: background `#FCD3D7`
- Active: background `#FBBFBB`

## 8. Empty State

- Illustrative graphic or icon
- Title: "No data available" or equivalent
- Subtitle: Explanation and suggested action
- Secondary button for suggested action
- No primary action displayed

## 9. Error State

- Title: "Something went wrong" or specific error message
- Description: User-friendly explanation
- Action button: "Try Again" or equivalent
- Log error internally, show generic message to user

## 10. Loading State

- Skeleton screens for content that will appear
- Spinner or progress indicator
- Disable interactive elements during loading
- Minimum loading indication duration for perceived performance

## 11. Responsive Design

- **Desktop (1024px+):** Full sidebar, expanded navigation
- **Tablet (768-1023px):** Reduced sidebar, condensed navigation
- **Mobile (<768px):** Hamburger menu, full-width drawer
- **Minimum width:** 320px
- **Maximum width:** Content max-width 1440px, centered

## 12. Accessibility

- Color contrast: Minimum 4.5:1 for normal text, 3:1 for large text
- Focus visible: Clear focus states on all interactive elements
- ARIA labels: On interactive elements, forms, dynamic content
- Keyboard navigation: Tab order logical, Escape closes drawers
- Screen reader: Semantic HTML, descriptive labels
- Reduced motion: Respect `prefers-reduced-motion` media query

## 13. State Management for UI

Every API-connected feature supports these states:

1. **Initial state** - Before data loads, showing skeleton or empty state
2. **Loading state** - During data fetching, spinner or skeleton
3. **Success state** - Data displayed successfully
4. **Empty state** - No data available for the current filter/context
5. **Error state** - API error occurred, retry option provided
6. **Validation state** - Form input validation errors displayed

The application must not break when API data is missing or endpoints return empty results.