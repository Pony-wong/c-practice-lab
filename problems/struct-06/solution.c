#include <stdio.h>

struct Student {
    char name[21];
    int score;
};

int main(void) {
    struct Student s;
    scanf("%20s %d", s.name, &s.score);
    printf("%s %d\n", s.name, s.score);
    return 0;
}
