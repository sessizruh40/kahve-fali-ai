# 🔐 User Privacy Update - Implementation Guide

## ✅ Frontend Changes Made:

### 1. User Context Created
**File:** `/app/frontend/contexts/UserContext.tsx`
- Generates unique user ID per device
- Stores in AsyncStorage
- Auto-initializes on app start

### 2. index.tsx Updated
**Changes:**
```typescript
// Import user context
import { useUser } from '../../contexts/UserContext';

// Use in component
const { userId, isLoading: userLoading } = useUser();

// Send user_id in API request
body: JSON.stringify({
  image_base64: selectedImage,
  user_id: userId, // ✅ Added
})
```

### 3. history.tsx Needs Update
**TODO:** Add user_id to GET /api/fortunes request

---

## 🔧 Backend Changes Needed:

### 1. Update FortuneRequest Model
```python
class FortuneRequest(BaseModel):
    image_base64: str
    user_id: str  # ✅ Add this
```

### 2. Update create_fortune endpoint
```python
fortune_doc = {
    "id": fortune_id,
    "user_id": request.user_id,  # ✅ Add this
    "fortune_text": fortune_text,
    "image_base64": request.image_base64,
    "created_at": datetime.utcnow()
}
```

### 3. Update get_fortune_history endpoint
```python
@api_router.get("/fortunes")
async def get_fortune_history(user_id: str):  # ✅ Add parameter
    fortunes = await db.fortunes.find(
        {"user_id": user_id}  # ✅ Filter by user_id
    ).sort("created_at", -1).limit(20).to_list(20)
```

### 4. Update delete_fortune endpoint
```python
@api_router.delete("/fortunes/{fortune_id}")
async def delete_fortune(fortune_id: str, user_id: str):  # ✅ Add parameter
    result = await db.fortunes.delete_one({
        "id": fortune_id,
        "user_id": user_id  # ✅ Security: only delete own fortunes
    })
```

---

## 📋 Next Steps:

1. ✅ User context created
2. ✅ index.tsx updated (sends user_id)
3. 🔄 Update history.tsx (send user_id in GET request)
4. 🔄 Update backend models (add user_id field)
5. 🔄 Update all backend endpoints (filter by user_id)
6. 🔄 Test thoroughly
7. 🔄 Deploy to Railway

---

## 🚀 Deployment:

After all changes:
```bash
# Backend
cd /app/backend
git add .
git commit -m "Add user privacy - user_id filtering"
git push origin main

# Frontend  
cd /app/frontend
# Update version
# Build new APK
eas build --platform android --profile production
```
