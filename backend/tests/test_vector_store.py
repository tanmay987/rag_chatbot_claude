"""Tests for VectorStore search functionality"""
import pytest
from vector_store import VectorStore, SearchResults
from models import Course, Lesson, CourseChunk

class TestVectorStoreSearch:
    """Tests for VectorStore search functionality"""

    def test_search_basic_query(self, populated_vector_store):
        """Test basic semantic search"""
        results = populated_vector_store.search(query="artificial intelligence")

        assert isinstance(results, SearchResults)
        assert results.error is None
        assert not results.is_empty()
        assert len(results.documents) > 0
        assert len(results.metadata) > 0

        print(f"Search results: {results.documents}")

    def test_search_with_course_filter(self, populated_vector_store):
        """Test search with course name filter"""
        results = populated_vector_store.search(
            query="learning",
            course_name="Introduction to Machine Learning"
        )

        assert isinstance(results, SearchResults)
        assert not results.is_empty()

        # All results should be from the specified course
        for meta in results.metadata:
            assert meta["course_title"] == "Introduction to Machine Learning"

    def test_search_with_lesson_filter(self, populated_vector_store):
        """Test search with lesson number filter"""
        results = populated_vector_store.search(
            query="learning",
            lesson_number=2
        )

        assert isinstance(results, SearchResults)
        assert not results.is_empty()

        # All results should be from lesson 2
        for meta in results.metadata:
            assert meta["lesson_number"] == 2

    def test_search_with_both_filters(self, populated_vector_store):
        """Test search with both course and lesson filters"""
        results = populated_vector_store.search(
            query="clustering",
            course_name="Introduction to Machine Learning",
            lesson_number=3
        )

        assert isinstance(results, SearchResults)
        assert not results.is_empty()

        # All results should match both filters
        for meta in results.metadata:
            assert meta["course_title"] == "Introduction to Machine Learning"
            assert meta["lesson_number"] == 3

    def test_search_nonexistent_course(self, populated_vector_store):
        """Test search with non-existent course name"""
        results = populated_vector_store.search(
            query="test",
            course_name="Nonexistent Course"
        )

        assert isinstance(results, SearchResults)
        assert results.error is not None
        assert "No course found" in results.error

    def test_search_no_results(self, populated_vector_store):
        """Test search that returns no results"""
        results = populated_vector_store.search(
            query="quantum blockchain cryptocurrency unicorn"
        )

        assert isinstance(results, SearchResults)
        # Either empty or very few results with low relevance
        print(f"No-match search results: {len(results.documents)} documents")

    def test_resolve_course_name_exact(self, populated_vector_store):
        """Test course name resolution with exact match"""
        resolved = populated_vector_store._resolve_course_name(
            "Introduction to Machine Learning"
        )

        assert resolved == "Introduction to Machine Learning"

    def test_resolve_course_name_partial(self, populated_vector_store):
        """Test course name resolution with partial match"""
        resolved = populated_vector_store._resolve_course_name(
            "Machine Learning"
        )

        assert resolved == "Introduction to Machine Learning"

    def test_resolve_course_name_fuzzy(self, populated_vector_store):
        """Test course name resolution with fuzzy match"""
        resolved = populated_vector_store._resolve_course_name(
            "ML Course"
        )

        # Should still resolve to the ML course
        assert resolved == "Introduction to Machine Learning"

    def test_add_and_retrieve_course(self, vector_store):
        """Test adding and retrieving a course"""
        course = Course(
            title="Test Course",
            instructor="Test Instructor",
            course_link="https://example.com/test",
            lessons=[
                Lesson(lesson_number=1, title="Test Lesson", lesson_link="https://example.com/test/1")
            ]
        )

        vector_store.add_course_metadata(course)

        # Verify course was added
        course_count = vector_store.get_course_count()
        assert course_count == 1

        existing_titles = vector_store.get_existing_course_titles()
        assert "Test Course" in existing_titles

    def test_get_lesson_link(self, populated_vector_store):
        """Test retrieving lesson link"""
        link = populated_vector_store.get_lesson_link(
            "Introduction to Machine Learning",
            2
        )

        assert link is not None
        assert "lesson2" in link

    def test_get_course_link(self, populated_vector_store):
        """Test retrieving course link"""
        link = populated_vector_store.get_course_link(
            "Introduction to Machine Learning"
        )

        assert link is not None
        assert "ml-course" in link

    def test_max_results_limit(self, populated_vector_store):
        """Test that max results limit is respected"""
        # Set a lower limit
        populated_vector_store.max_results = 2

        results = populated_vector_store.search(query="learning")

        assert len(results.documents) <= 2

    def test_search_with_custom_limit(self, populated_vector_store):
        """Test search with custom limit parameter"""
        results = populated_vector_store.search(query="learning", limit=1)

        assert len(results.documents) <= 1


class TestVectorStoreData:
    """Tests for vector store data management"""

    def test_get_course_count(self, populated_vector_store):
        """Test getting course count"""
        count = populated_vector_store.get_course_count()
        assert count == 1

    def test_get_existing_course_titles(self, populated_vector_store):
        """Test getting existing course titles"""
        titles = populated_vector_store.get_existing_course_titles()
        assert isinstance(titles, list)
        assert len(titles) == 1
        assert "Introduction to Machine Learning" in titles

    def test_get_all_courses_metadata(self, populated_vector_store):
        """Test getting all course metadata"""
        metadata = populated_vector_store.get_all_courses_metadata()

        assert isinstance(metadata, list)
        assert len(metadata) == 1

        course_meta = metadata[0]
        assert course_meta["title"] == "Introduction to Machine Learning"
        assert course_meta["instructor"] == "Dr. Jane Smith"
        assert "lessons" in course_meta
        assert len(course_meta["lessons"]) == 3

    def test_clear_all_data(self, populated_vector_store):
        """Test clearing all data"""
        # Verify data exists
        assert populated_vector_store.get_course_count() > 0

        # Clear data
        populated_vector_store.clear_all_data()

        # Verify data is cleared
        assert populated_vector_store.get_course_count() == 0
        assert len(populated_vector_store.get_existing_course_titles()) == 0


class TestSearchResults:
    """Tests for SearchResults dataclass"""

    def test_from_chroma_with_results(self):
        """Test creating SearchResults from ChromaDB results"""
        chroma_results = {
            'documents': [['doc1', 'doc2']],
            'metadatas': [[{'key': 'value1'}, {'key': 'value2'}]],
            'distances': [[0.1, 0.2]]
        }

        results = SearchResults.from_chroma(chroma_results)

        assert len(results.documents) == 2
        assert len(results.metadata) == 2
        assert len(results.distances) == 2
        assert results.error is None

    def test_from_chroma_empty(self):
        """Test creating SearchResults from empty ChromaDB results"""
        chroma_results = {
            'documents': [[]],
            'metadatas': [[]],
            'distances': [[]]
        }

        results = SearchResults.from_chroma(chroma_results)

        assert len(results.documents) == 0
        assert results.is_empty()

    def test_empty_with_error(self):
        """Test creating empty SearchResults with error"""
        results = SearchResults.empty("Test error message")

        assert results.is_empty()
        assert results.error == "Test error message"

    def test_is_empty(self):
        """Test is_empty method"""
        empty_results = SearchResults(documents=[], metadata=[], distances=[])
        non_empty_results = SearchResults(documents=['doc'], metadata=[{}], distances=[0.1])

        assert empty_results.is_empty()
        assert not non_empty_results.is_empty()
