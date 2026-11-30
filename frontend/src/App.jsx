import { useState, useEffect } from 'react'

function App() {
  const [activeChat, setActiveChat] = useState('')
  const [loginInput, setLoginInput] = useState('')

  const [categories, setCategories] = useState([])
  const [selectedCategory, setSelectedCategory] = useState(null)
  const [messages, setMessages] = useState([])
  const [loadingMessages, setLoadingMessages] = useState(false)
  const [isSyncing, setIsSyncing] = useState(false)

  const [question, setQuestion] = useState('')
  const [aiAnswer, setAiAnswer] = useState(null)
  const [loadingAnswer, setLoadingAnswer] = useState(false)

  const handleLogin = (e) => {
    e.preventDefault()
    if (loginInput.trim()) {
      setActiveChat(loginInput.trim())
    }
  }

  const fetchCategories = () => {
    fetch('http://127.0.0.1:8000/api/v1/categories')
      .then(res => res.json())
      .then(data => setCategories(data))
      .catch(err => console.error("Ошибка при загрузке:", err))
  }

  useEffect(() => {
    if (activeChat) {
      fetchCategories()
    }
  }, [activeChat])

  const handleSync = () => {
    setIsSyncing(true)
    fetch(`http://127.0.0.1:8000/api/v1/ingest/telegram/sync?chat_id=${encodeURIComponent(activeChat)}`, { 
      method: 'POST' 
    })
      .then(async res => {
        const data = await res.json()
        if (!res.ok) throw new Error(data.detail || 'Ошибка сервера')
        return data
      })
      .then((data) => {
        setIsSyncing(false)
        fetchCategories()
        alert(`Синхронизация успешна! Скачано новых сообщений: ${data.synced_messages}`)
      })
      .catch(err => {
        console.error("Ошибка синхронизации:", err)
        setIsSyncing(false)
        alert(`Ошибка: ${err.message}`)
      })
  }

  const handleCategoryClick = (category) => {
    setSelectedCategory(category)
    setLoadingMessages(true)
    setAiAnswer(null)
    
    fetch(`http://127.0.0.1:8000/api/v1/categories/${category.id}/messages`)
      .then(res => res.json())
      .then(data => {
        setMessages(data)
        setLoadingMessages(false)
      })
      .catch(err => {
        console.error("Ошибка при загрузке сообщений:", err)
        setLoadingMessages(false)
      })
  }

  const handleAskQuestion = (e) => {
    e.preventDefault()
    if (!question.trim()) return

    setLoadingAnswer(true)
    setAiAnswer(null)

    fetch(`http://127.0.0.1:8000/api/v1/search/ask?question=${encodeURIComponent(question)}`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      }
    })
      .then(async res => {
        const data = await res.json()
        if (!res.ok) throw new Error(data.detail || 'Ошибка сервера')
        return data
      })
      .then((data) => {
        setAiAnswer(data.answer)
        setLoadingAnswer(false)
        setQuestion('')
      })
      .catch(err => {
        console.error("Ошибка при генерации ответа:", err)
        setAiAnswer("Извините, произошла ошибка при обращении к ИИ.")
        setLoadingAnswer(false)
      })
  }

  const handleLogout = () => {
    setActiveChat('')
    setCategories([])
    setSelectedCategory(null)
    setMessages([])
  }

  // ==========================================
  // ЭКРАН ВХОДА (ПОИСК ПО ЦЕНТРУ, НАДПИСЬ ВЫШЕ)
  // ==========================================
import { useState, useEffect } from 'react'

function App() {
  const [activeChat, setActiveChat] = useState('')
  const [loginInput, setLoginInput] = useState('')

  const [categories, setCategories] = useState([])
  const [selectedCategory, setSelectedCategory] = useState(null)
  const [messages, setMessages] = useState([])
  const [loadingMessages, setLoadingMessages] = useState(false)
  const [isSyncing, setIsSyncing] = useState(false)

  const [question, setQuestion] = useState('')
  const [aiAnswer, setAiAnswer] = useState(null)
  const [loadingAnswer, setLoadingAnswer] = useState(false)

  const handleLogin = (e) => {
    e.preventDefault()
    if (loginInput.trim()) {
      setActiveChat(loginInput.trim())
    }
  }

  const fetchCategories = () => {
    fetch('http://127.0.0.1:8000/api/v1/categories')
      .then(res => res.json())
      .then(data => setCategories(data))
      .catch(err => console.error("Ошибка при загрузке:", err))
  }

  useEffect(() => {
    if (activeChat) {
      fetchCategories()
    }
  }, [activeChat])

  const handleSync = () => {
    setIsSyncing(true)
    fetch(`http://127.0.0.1:8000/api/v1/ingest/telegram/sync?chat_id=${encodeURIComponent(activeChat)}`, { 
      method: 'POST' 
    })
      .then(async res => {
        const data = await res.json()
        if (!res.ok) throw new Error(data.detail || 'Ошибка сервера')
        return data
      })
      .then((data) => {
        setIsSyncing(false)
        fetchCategories()
        alert(`Синхронизация успешна! Скачано новых сообщений: ${data.synced_messages}`)
      })
      .catch(err => {
        console.error("Ошибка синхронизации:", err)
        setIsSyncing(false)
        alert(`Ошибка: ${err.message}`)
      })
  }

  const handleCategoryClick = (category) => {
    setSelectedCategory(category)
    setLoadingMessages(true)
    setAiAnswer(null)
    
    fetch(`http://127.0.0.1:8000/api/v1/categories/${category.id}/messages`)
      .then(res => res.json())
      .then(data => {
        setMessages(data)
        setLoadingMessages(false)
      })
      .catch(err => {
        console.error("Ошибка при загрузке сообщений:", err)
        setLoadingMessages(false)
      })
  }

  const handleAskQuestion = (e) => {
    e.preventDefault()
    if (!question.trim()) return

    setLoadingAnswer(true)
    setAiAnswer(null)

    fetch(`http://127.0.0.1:8000/api/v1/search/ask?question=${encodeURIComponent(question)}`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      }
    })
      .then(async res => {
        const data = await res.json()
        if (!res.ok) throw new Error(data.detail || 'Ошибка сервера')
        return data
      })
      .then((data) => {
        setAiAnswer(data.answer)
        setLoadingAnswer(false)
        setQuestion('')
      })
      .catch(err => {
        console.error("Ошибка при генерации ответа:", err)
        setAiAnswer("Извините, произошла ошибка при обращении к ИИ.")
        setLoadingAnswer(false)
      })
  }

  const handleLogout = () => {
    setActiveChat('')
    setCategories([])
    setSelectedCategory(null)
    setMessages([])
  }

  // ==========================================
  // ЭКРАН ВХОДА (ПОИСК ПО ЦЕНТРУ, НАДПИСЬ ВЫШЕ)
  // ==========================================
  if (!activeChat) {
    return (
      <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '100vh', background: '#FFFFFF', fontFamily: 'system-ui, -apple-system, sans-serif' }}>
        
        {/* 👆 Надпись сдвинута чуть выше над поиском за счет отрицательного отступа */}
        <h1 style={{ fontSize: '3rem', fontWeight: '500', color: '#1F2937', marginBottom: '8px', letterSpacing: '-0.02em', marginTop: '-24px' }}>
          <span style={{ 
            background: 'linear-gradient(90deg, #4285F4, #D96570, #9B72CB)', 
            WebkitBackgroundClip: 'text', 
            WebkitTextFillColor: 'transparent' 
          }}>
            CampusMind
          </span>
        </h1>
        <p style={{ fontSize: '1.1rem', color: '#6B7280', marginBottom: '40px' }}>
          Введите @username для интеллектуального анализа чата
        </p>
        
        <form onSubmit={handleLogin} style={{ 
          display: 'flex', 
          width: '100%', 
          maxWidth: '560px', 
          background: '#F3F4F6', 
          borderRadius: '32px', 
          padding: '8px 8px 8px 24px', 
          alignItems: 'center',
          boxShadow: '0 2px 6px rgba(0,0,0,0.05)'
        }}>
          <input 
            type="text" 
            value={loginInput}
            onChange={(e) => setLoginInput(e.target.value)}
            placeholder="Например, @my_chat_id"
            style={{ flex: 1, background: 'transparent', border: 'none', fontSize: '16px', outline: 'none', color: '#1F2937' }}
            autoFocus
          />
          <button 
            type="submit"
            style={{ 
              background: '#1F2937', 
              color: '#FFFFFF', 
              border: 'none', 
              padding: '12px 24px', 
              borderRadius: '24px', 
              fontSize: '15px', 
              fontWeight: '500', 
              cursor: 'pointer',
              transition: 'all 0.2s ease'
            }}
          >
            Подключить
          </button>
        </form>
      </div>
    )
  }

  // ==========================================
  // ОСНОВНОЙ ИНТЕРФЕЙС (DASHBOARD)
  // ==========================================
  return (
    <div style={{ position: 'fixed', top: 0, left: 0, width: '100vw', height: '100vh', display: 'flex', fontFamily: 'system-ui, -apple-system, sans-serif', color: '#1F2937', background: '#FFFFFF', boxSizing: 'border-box' }}>
      
      {/* САЙДБАР */}
      <div style={{ width: '320px', borderRight: '1px solid #F3F4F6', display: 'flex', flexDirection: 'column', background: '#F9FAFB', height: '100%', boxSizing: 'border-box' }}>
        <div style={{ padding: '24px', borderBottom: '1px solid #F3F4F6', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div>
            <h2 style={{ margin: 0, fontSize: '1.2rem', fontWeight: '600' }}>
               <span style={{ background: 'linear-gradient(90deg, #4285F4, #9B72CB)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent' }}>CampusMind</span>
            </h2>
            <span style={{ fontSize: '13px', color: '#6B7280' }}>{activeChat}</span>
          </div>
          <button 
            onClick={handleLogout}
            style={{ background: 'transparent', color: '#6B7280', border: 'none', cursor: 'pointer', fontSize: '13px' }}
          >
            Выйти
          </button>
        </div>

        <div style={{ padding: '16px 24px', display: 'flex', justifyContent: 'center' }}>
          <button 
            onClick={handleSync}
            disabled={isSyncing}
            style={{ 
              width: '100%',
              background: isSyncing ? '#F3F4F6' : '#FFFFFF', 
              color: isSyncing ? '#9CA3AF' : '#1F2937', 
              border: '1px solid #E5E7EB', 
              padding: '10px 0', 
              borderRadius: '8px', 
              cursor: isSyncing ? 'not-allowed' : 'pointer', 
              fontWeight: '500',
              fontSize: '14px',
              boxShadow: isSyncing ? 'none' : '0 1px 2px rgba(0,0,0,0.05)'
            }}
          >
            {isSyncing ? 'Анализ...' : 'Синхронизировать'}
          </button>
        </div>

        <div style={{ flex: 1, overflowY: 'auto', padding: '0 16px' }}>
          <h3 style={{ fontSize: '12px', textTransform: 'uppercase', color: '#9CA3AF', letterSpacing: '0.05em', margin: '0 0 12px 8px' }}>Папки</h3>
          {categories.length === 0 ? <p style={{ color: '#9CA3AF', fontSize: '14px', marginLeft: '8px' }}>Пусто...</p> : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
              {categories.map(cat => (
                <div 
                  key={cat.id} 
                  onClick={() => handleCategoryClick(cat)}
                  style={{ 
                    padding: '10px 12px', 
                    borderRadius: '8px', 
                    background: selectedCategory?.id === cat.id ? '#E0E7FF' : 'transparent', 
                    color: selectedCategory?.id === cat.id ? '#3730A3' : '#374151', 
                    cursor: 'pointer', 
                    transition: 'all 0.1s ease',
                    fontWeight: selectedCategory?.id === cat.id ? '500' : '400'
                  }}
                >
                  <div style={{ fontSize: '14px' }}>{cat.name}</div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* РАБОЧАЯ ЗОНА */}
      <div style={{ flex: 1, padding: '40px', display: 'flex', flexDirection: 'column', overflowY: 'auto', background: '#FFFFFF', height: '100%', boxSizing: 'border-box' }}>
        <div style={{ maxWidth: '800px', width: '100%', margin: '0 auto', display: 'flex', flexDirection: 'column', flex: 1 }}>
          {selectedCategory ? (
            <>
              <h2 style={{ fontSize: '1.8rem', fontWeight: '500', margin: '0 0 8px 0', color: '#1F2937' }}>
                {selectedCategory.name}
              </h2>
              <p style={{ color: '#6B7280', margin: '0 0 30px 0', fontSize: '14px' }}>{selectedCategory.description}</p>

              {/* СТРОГАЯ ФОРМА ВОПРОСА */}
              <div style={{ marginBottom: '30px' }}>
                <form onSubmit={handleAskQuestion} style={{ 
                  display: 'flex', 
                  background: '#F9FAFB', 
                  borderRadius: '24px', 
                  padding: '6px 6px 6px 20px', 
                  alignItems: 'center',
                  border: '1px solid #E5E7EB'
                }}>
                  <input 
                    type="text" 
                    value={question} 
                    onChange={(e) => setQuestion(e.target.value)}
                    placeholder={`Спросить ИИ о папке "${selectedCategory.name}"...`}
                    style={{ flex: 1, background: 'transparent', border: 'none', fontSize: '15px', outline: 'none', color: '#1F2937' }}
                  />
                  <button type="submit" style={{ 
                    background: '#1F2937', 
                    color: '#FFFFFF', 
                    border: 'none', 
                    borderRadius: '20px', 
                    padding: '8px 16px',
                    fontSize: '14px',
                    fontWeight: '500',
                    cursor: 'pointer' 
                  }}>
                    Спросить
                  </button>
                </form>

                {loadingAnswer && <p style={{ color: '#6B7280', fontSize: '14px', margin: '12px 0 0 16px' }}>Анализирую...</p>}
                {aiAnswer && (
                  <div style={{ marginTop: '16px', background: '#F9FAFB', padding: '16px 20px', borderRadius: '16px', border: '1px solid #E5E7EB' }}>
                    <p style={{ margin: 0, color: '#374151', fontSize: '15px', lineHeight: '1.5' }}>{aiAnswer}</p>
                  </div>
                )}
              </div>
              
              {/* СООБЩЕНИЯ */}
              {loadingMessages ? <p style={{ color: '#9CA3AF' }}>Загрузка...</p> : (
                messages.length === 0 ? <p style={{ color: '#9CA3AF' }}>Здесь пока нет сообщений.</p> : (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '20px', paddingBottom: '40px' }}>
                    {messages.map(msg => (
                      <div key={msg.id} style={{ display: 'flex', flexDirection: 'column' }}>
                        <span style={{ fontSize: '12px', color: '#9CA3AF', marginBottom: '4px' }}>
                          {new Date(msg.source_created_at).toLocaleString('ru-RU', { hour: '2-digit', minute: '2-digit', day: 'numeric', month: 'short' })}
                        </span>
                        <div style={{ 
                          background: '#F9FAFB', 
                          padding: '16px', 
                          borderRadius: '0 16px 16px 16px', 
                          border: '1px solid #F3F4F6',
                          maxWidth: '85%'
                        }}>
                          {msg.summary && (
                            <div style={{ marginBottom: '8px', paddingBottom: '8px', borderBottom: '1px solid #E5E7EB' }}>
                              <span style={{ color: '#4F46E5', fontSize: '12px', fontWeight: '600', textTransform: 'uppercase', letterSpacing: '0.05em' }}>Смысл</span>
                              <p style={{ margin: '4px 0 0 0', color: '#1F2937', fontSize: '14px', fontWeight: '500' }}>{msg.summary}</p>
                            </div>
                          )}
                          <p style={{ margin: 0, whiteSpace: 'pre-wrap', lineHeight: '1.5', color: '#4B5563', fontSize: '15px' }}>
                            {msg.content}
                          </p>
                        </div>
                      </div>
                    ))}
                  </div>
                )
              )}
            </>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '100%', color: '#9CA3AF' }}>
              <div style={{ fontSize: '48px', marginBottom: '16px' }}>✨</div>
              <h3 style={{ margin: '0 0 8px 0', color: '#4B5563', fontWeight: '500' }}>Выберите категорию</h3>
              <p style={{ margin: 0, fontSize: '14px' }}>Или запустите синхронизацию для анализа новых сообщений</p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

export default App

  // ==========================================
  // ОСНОВНОЙ ИНТЕРФЕЙС (DASHBOARD)
  // ==========================================
  return (
    <div style={{ position: 'fixed', top: 0, left: 0, width: '100vw', height: '100vh', display: 'flex', fontFamily: 'system-ui, -apple-system, sans-serif', color: '#1F2937', background: '#FFFFFF', boxSizing: 'border-box' }}>
      
      {/* САЙДБАР */}
      <div style={{ width: '320px', borderRight: '1px solid #F3F4F6', display: 'flex', flexDirection: 'column', background: '#F9FAFB', height: '100%', boxSizing: 'border-box' }}>
        <div style={{ padding: '24px', borderBottom: '1px solid #F3F4F6', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div>
            <h2 style={{ margin: 0, fontSize: '1.2rem', fontWeight: '600' }}>
               <span style={{ background: 'linear-gradient(90deg, #4285F4, #9B72CB)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent' }}>CampusMind</span>
            </h2>
            <span style={{ fontSize: '13px', color: '#6B7280' }}>{activeChat}</span>
          </div>
          <button 
            onClick={handleLogout}
            style={{ background: 'transparent', color: '#6B7280', border: 'none', cursor: 'pointer', fontSize: '13px' }}
          >
            Выйти
          </button>
        </div>

        <div style={{ padding: '16px 24px', display: 'flex', justifyContent: 'center' }}>
          <button 
            onClick={handleSync}
            disabled={isSyncing}
            style={{ 
              width: '100%',
              background: isSyncing ? '#F3F4F6' : '#FFFFFF', 
              color: isSyncing ? '#9CA3AF' : '#1F2937', 
              border: '1px solid #E5E7EB', 
              padding: '10px 0', 
              borderRadius: '8px', 
              cursor: isSyncing ? 'not-allowed' : 'pointer', 
              fontWeight: '500',
              fontSize: '14px',
              boxShadow: isSyncing ? 'none' : '0 1px 2px rgba(0,0,0,0.05)'
            }}
          >
            {isSyncing ? 'Анализ...' : 'Синхронизировать'}
          </button>
        </div>

        <div style={{ flex: 1, overflowY: 'auto', padding: '0 16px' }}>
          <h3 style={{ fontSize: '12px', textTransform: 'uppercase', color: '#9CA3AF', letterSpacing: '0.05em', margin: '0 0 12px 8px' }}>Папки</h3>
          {categories.length === 0 ? <p style={{ color: '#9CA3AF', fontSize: '14px', marginLeft: '8px' }}>Пусто...</p> : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
              {categories.map(cat => (
                <div 
                  key={cat.id} 
                  onClick={() => handleCategoryClick(cat)}
                  style={{ 
                    padding: '10px 12px', 
                    borderRadius: '8px', 
                    background: selectedCategory?.id === cat.id ? '#E0E7FF' : 'transparent', 
                    color: selectedCategory?.id === cat.id ? '#3730A3' : '#374151', 
                    cursor: 'pointer', 
                    transition: 'all 0.1s ease',
                    fontWeight: selectedCategory?.id === cat.id ? '500' : '400'
                  }}
                >
                  <div style={{ fontSize: '14px' }}>{cat.name}</div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* РАБОЧАЯ ЗОНА */}
      <div style={{ flex: 1, padding: '40px', display: 'flex', flexDirection: 'column', overflowY: 'auto', background: '#FFFFFF', height: '100%', boxSizing: 'border-box' }}>
        <div style={{ maxWidth: '800px', width: '100%', margin: '0 auto', display: 'flex', flexDirection: 'column', flex: 1 }}>
          {selectedCategory ? (
            <>
              <h2 style={{ fontSize: '1.8rem', fontWeight: '500', margin: '0 0 8px 0', color: '#1F2937' }}>
                {selectedCategory.name}
              </h2>
              <p style={{ color: '#6B7280', margin: '0 0 30px 0', fontSize: '14px' }}>{selectedCategory.description}</p>

              {/* СТРОГАЯ ФОРМА ВОПРОСА */}
              <div style={{ marginBottom: '30px' }}>
                <form onSubmit={handleAskQuestion} style={{ 
                  display: 'flex', 
                  background: '#F9FAFB', 
                  borderRadius: '24px', 
                  padding: '6px 6px 6px 20px', 
                  alignItems: 'center',
                  border: '1px solid #E5E7EB'
                }}>
                  <input 
                    type="text" 
                    value={question} 
                    onChange={(e) => setQuestion(e.target.value)}
                    placeholder={`Спросить ИИ о папке "${selectedCategory.name}"...`}
                    style={{ flex: 1, background: 'transparent', border: 'none', fontSize: '15px', outline: 'none', color: '#1F2937' }}
                  />
                  <button type="submit" style={{ 
                    background: '#1F2937', 
                    color: '#FFFFFF', 
                    border: 'none', 
                    borderRadius: '20px', 
                    padding: '8px 16px',
                    fontSize: '14px',
                    fontWeight: '500',
                    cursor: 'pointer' 
                  }}>
                    Спросить
                  </button>
                </form>

                {loadingAnswer && <p style={{ color: '#6B7280', fontSize: '14px', margin: '12px 0 0 16px' }}>Анализирую...</p>}
                {aiAnswer && (
                  <div style={{ marginTop: '16px', background: '#F9FAFB', padding: '16px 20px', borderRadius: '16px', border: '1px solid #E5E7EB' }}>
                    <p style={{ margin: 0, color: '#374151', fontSize: '15px', lineHeight: '1.5' }}>{aiAnswer}</p>
                  </div>
                )}
              </div>
              
              {/* СООБЩЕНИЯ */}
              {loadingMessages ? <p style={{ color: '#9CA3AF' }}>Загрузка...</p> : (
                messages.length === 0 ? <p style={{ color: '#9CA3AF' }}>Здесь пока нет сообщений.</p> : (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '20px', paddingBottom: '40px' }}>
                    {messages.map(msg => (
                      <div key={msg.id} style={{ display: 'flex', flexDirection: 'column' }}>
                        <span style={{ fontSize: '12px', color: '#9CA3AF', marginBottom: '4px' }}>
                          {new Date(msg.source_created_at).toLocaleString('ru-RU', { hour: '2-digit', minute: '2-digit', day: 'numeric', month: 'short' })}
                        </span>
                        <div style={{ 
                          background: '#F9FAFB', 
                          padding: '16px', 
                          borderRadius: '0 16px 16px 16px', 
                          border: '1px solid #F3F4F6',
                          maxWidth: '85%'
                        }}>
                          {msg.summary && (
                            <div style={{ marginBottom: '8px', paddingBottom: '8px', borderBottom: '1px solid #E5E7EB' }}>
                              <span style={{ color: '#4F46E5', fontSize: '12px', fontWeight: '600', textTransform: 'uppercase', letterSpacing: '0.05em' }}>Смысл</span>
                              <p style={{ margin: '4px 0 0 0', color: '#1F2937', fontSize: '14px', fontWeight: '500' }}>{msg.summary}</p>
                            </div>
                          )}
                          <p style={{ margin: 0, whiteSpace: 'pre-wrap', lineHeight: '1.5', color: '#4B5563', fontSize: '15px' }}>
                            {msg.content}
                          </p>
                        </div>
                      </div>
                    ))}
                  </div>
                )
              )}
            </>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '100%', color: '#9CA3AF' }}>
              <div style={{ fontSize: '48px', marginBottom: '16px' }}>✨</div>
              <h3 style={{ margin: '0 0 8px 0', color: '#4B5563', fontWeight: '500' }}>Выберите категорию</h3>
              <p style={{ margin: 0, fontSize: '14px' }}>Или запустите синхронизацию для анализа новых сообщений</p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

export default App