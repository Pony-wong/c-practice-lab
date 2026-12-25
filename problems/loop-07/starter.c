#include <stdio.h>

int main(void) {
    int groups, people, score, sum = 0;
    scanf("%d %d", &groups, &people);
    for (int i = 0; i < groups; i++) {
        for (int j = 0; j < people; j++) {
            scanf("%d", &score);
            sum += score;
        }
        printf("%d\n", sum);
    }
    return 0;
}
