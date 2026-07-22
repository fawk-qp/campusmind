import { useState, useEffect } from 'react'

function App() {
  const [categories, setCategories] = useState([])
  const [selectedCategory, setSelectedCategory] = useState(null)
  const [messages, setMessages] = useState([])
  const [loadingMessages, setLoadingMessages] = useState(false)
  const [isSyncing, setIsSyncing] = useState(false)

  const [question, setQuestion] = useState('')
  const [aiAnswer, setAiAnswer] = useState(null)
  const [loadingAnswer, setLoadingAnswer] = useState(false)

  const fetchCategories = () => {
    fetch('http://127.0.0.1:8000/api/v1/categories')
      .then(res => res.json())
      .then(data => setCategories(data))
      .catch(err => console.error("Ошибка при загрузке:", err))
  }

  useEffect(() => {
    fetchCategories()
  }, [])

  const handleSync = () => {
    setIsSyncing(true)
    fetch('http://127.0.0.1:8000/api/v1/sync', { method: 'POST' })
      .then(res => res.json())
      .then(() => {
        setIsSyncing(false)
        fetchCategories()
        alert('Синхронизация прошла успешно!')
      })
      .catch(err => {
        console.error("Ошибка синхронизации:", err)
        setIsSyncing(false)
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
    setTimeout(() => {
      setAiAnswer(`Ответ на ваш вопрос "${question}" по теме "${selectedCategory.name}": вся актуальная информация учтена в выжимках выше.`)
      setLoadingAnswer(false)
      setQuestion('')
    }, 1000)
  }

  return (
    <div style={{ 
      position: 'fixed', 
      top: 0, 
      left: 0, 
      width: '100vw', 
      height: '100vh', 
      display: 'flex', 
      fontFamily: 'sans-serif', 
      color: '#1F2937', 
      background: '#FFFDF8',
      margin: 0,
      padding: 0,
      boxSizing: 'border-box',
      overflow: 'hidden'
    }}>
      
      {/* САЙДБАР */}
      <div style={{ width: '624px', borderRight: '1px solid #E5E7EB', padding: '20px', display: 'flex', flexDirection: 'column', background: '#F3F4F6', height: '100%', boxSizing: 'border-box' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
          <h2 style={{ margin: 0, color: '#0F766E' }}>CampusMind</h2>
          <button 
            onClick={handleSync}
            disabled={isSyncing}
            style={{
              background: '#FDE047',
              color: '#FFFFFF',
              border: 'none',
              padding: '8px 14px',
              borderRadius: '6px',
              cursor: 'pointer',
              fontWeight: 'bold'
            }}
          >
            {isSyncing ? 'Обновление...' : 'Обновить'}
          </button>
        </div>

        <div style={{ flex: 1, overflowY: 'auto' }}>
          {categories.length === 0 ? <p style={{ color: '#6B7280' }}>Нет папок...</p> : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              {categories.map(cat => (
                <div 
                  key={cat.id} 
                  onClick={() => handleCategoryClick(cat)}
                  style={{
                    padding: '15px',
                    borderRadius: '10px',
                    background: selectedCategory?.id === cat.id ? '#0F766E' : '#FFFFFF',
                    color: selectedCategory?.id === cat.id ? '#FFFFFF' : '#1F2937',
                    cursor: 'pointer',
                    boxShadow: '0 1px 3px rgba(0,0,0,0.05)',
                    border: selectedCategory?.id === cat.id ? '1px solid #14B8A6' : '1px solid #E5E7EB',
                    transition: 'all 0.2s'
                  }}
                >
                  <h4 style={{ margin: '0 0 5px 0' }}>{cat.name}</h4>
                  <span style={{ fontSize: '12px', opacity: 0.8 }}>{cat.description}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* ОКНО СООБЩЕНИЙ И Q&A */}
      <div style={{ flex: 1, padding: '30px 50px', display: 'flex', flexDirection: 'column', overflowY: 'auto', background: '#FFFDF8', height: '100%', boxSizing: 'border-box' }}>
        <div style={{ maxWidth: '900px', width: '100%', margin: '0 auto', display: 'flex', flexDirection: 'column', flex: 1 }}>
          {selectedCategory ? (
            <>
              <h2 style={{ borderBottom: '2px solid #0F766E', paddingBottom: '15px', marginBottom: '20px', color: '#0F766E' }}>
                {selectedCategory.name}
              </h2>

              {/* Блок вопросов к ИИ */}
              <div style={{ background: '#FFFFFF', padding: '15px', borderRadius: '10px', marginBottom: '20px', border: '1px solid #E5E7EB', boxShadow: '0 1px 3px rgba(0,0,0,0.05)' }}>
                <form onSubmit={handleAskQuestion} style={{ display: 'flex', gap: '10px' }}>
                  <input 
                    type="text" 
                    value={question} 
                    onChange={(e) => setQuestion(e.target.value)}
                    placeholder={`Задать вопрос по теме "${selectedCategory.name}"...`}
                    style={{ flex: 1, padding: '10px', borderRadius: '6px', background: '#F9FAFB', border: '1px solid #D1D5DB', color: '#1F2937' }}
                  />
                  <button type="submit" style={{ padding: '10px 20px', background: '#FDE047', color: '#FFFFFF', border: 'none', borderRadius: '6px', cursor: 'pointer', fontWeight: 'bold' }}>
                    Спросить ИИ
                  </button>
                </form>

                {loadingAnswer && <p style={{ color: '#4B5563', marginTop: '10px' }}>Думаю над ответом...</p>}
                {aiAnswer && (
                  <div style={{ marginTop: '15px', background: '#F3F4F6', padding: '12px', borderRadius: '6px', borderLeft: '4px solid #FDE047' }}>
                    <strong>Ответ ИИ:</strong>
                    <p style={{ margin: '5px 0 0 0', color: '#1F2937' }}>{aiAnswer}</p>
                  </div>
                )}
              </div>
              
              {loadingMessages ? <p style={{ color: '#6B7280' }}>Загрузка сообщений...</p> : (
                messages.length === 0 ? <p style={{ color: '#6B7280' }}>В этой папке пока пусто.</p> : (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '15px', flex: 1, paddingBottom: '30px' }}>
                    {messages.map(msg => (
                      <div key={msg.id} style={{ background: '#FFFFFF', padding: '15px', borderRadius: '10px', border: '1px solid #E5E7EB', boxShadow: '0 1px 3px rgba(0,0,0,0.05)' }}>
                        <p style={{ margin: '0 0 10px 0', fontSize: '0.8em', color: '#6B7280' }}>
                          {new Date(msg.source_created_at).toLocaleString('ru-RU')}
                        </p>
                        {msg.summary && (
                          <div style={{ background: '#F0FDFA', padding: '10px', borderRadius: '6px', marginBottom: '10px', borderLeft: '4px solid #0F766E' }}>
                            <strong style={{ color: '#0F766E', fontSize: '0.9em' }}>Суть:</strong> {msg.summary}
                          </div>
                        )}
                        <p style={{ margin: 0, whiteSpace: 'pre-wrap', lineHeight: '1.4', color: '#374151' }}>
                          {msg.content}
                        </p>
                      </div>
                    ))}
                  </div>
                )
              )}
            </>
          ) : (
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%', color: '#9CA3AF' }}>
              <h3>Выберите папку слева или нажмите «Обновить»</h3>
            </div>
          )}
        </div>
      </div>
      
    </div>
  )
}

export default App